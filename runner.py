import hashlib
import math
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import psutil

if os.name == "nt":
    import ctypes
    from ctypes import wintypes

    class BasicLimits(ctypes.Structure):
        _fields_ = [
            ("per_process_time", ctypes.c_longlong),
            ("per_job_time", ctypes.c_longlong),
            ("flags", wintypes.DWORD),
            ("min_working_set", ctypes.c_size_t),
            ("max_working_set", ctypes.c_size_t),
            ("active_processes", wintypes.DWORD),
            ("affinity", ctypes.c_size_t),
            ("priority", wintypes.DWORD),
            ("scheduling", wintypes.DWORD),
        ]

    class ExtendedLimits(ctypes.Structure):
        _fields_ = [
            ("basic", BasicLimits),
            ("reserved_io", ctypes.c_ulonglong * 6),
            ("unused", ctypes.c_size_t * 4),
        ]

    class Accounting(ctypes.Structure):
        _fields_ = [
            ("user_time", ctypes.c_longlong),
            ("kernel_time", ctypes.c_longlong),
            ("period_user_time", ctypes.c_longlong),
            ("period_kernel_time", ctypes.c_longlong),
            ("page_faults", wintypes.DWORD),
            ("processes", wintypes.DWORD),
            ("active_processes", wintypes.DWORD),
            ("terminated_processes", wintypes.DWORD),
        ]

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.argtypes = (ctypes.c_void_p, wintypes.LPCWSTR)
    kernel.CreateJobObjectW.restype = wintypes.HANDLE
    kernel.AssignProcessToJobObject.argtypes = (wintypes.HANDLE, wintypes.HANDLE)
    kernel.AssignProcessToJobObject.restype = wintypes.BOOL
    kernel.SetInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD)
    kernel.SetInformationJobObject.restype = wintypes.BOOL
    kernel.QueryInformationJobObject.argtypes = (wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p)
    kernel.QueryInformationJobObject.restype = wintypes.BOOL
    kernel.TerminateJobObject.argtypes = (wintypes.HANDLE, wintypes.UINT)
    kernel.TerminateJobObject.restype = wintypes.BOOL
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE

    JOB_ACCOUNTING = 1
    JOB_EXTENDED_LIMITS = 9
    JOB_KILL_ON_CLOSE = 0x2000
    PROCESS_TERMINATE_AND_SET_QUOTA = 0x101
    CREATE_SUSPENDED = 0x4

    class WindowsJob:
        def __init__(self):
            self.handle = kernel.CreateJobObjectW(None, None)
            if not self.handle:
                raise ctypes.WinError(ctypes.get_last_error())
            info = ExtendedLimits()
            info.basic.flags = JOB_KILL_ON_CLOSE
            if not kernel.SetInformationJobObject(self.handle, JOB_EXTENDED_LIMITS, ctypes.byref(info), ctypes.sizeof(info)):
                error = ctypes.WinError(ctypes.get_last_error())
                self.close()
                raise error

        def attach(self, pid):
            handle = kernel.OpenProcess(PROCESS_TERMINATE_AND_SET_QUOTA, False, pid)
            if not handle:
                raise ctypes.WinError(ctypes.get_last_error())
            try:
                if not kernel.AssignProcessToJobObject(self.handle, handle):
                    raise ctypes.WinError(ctypes.get_last_error())
            finally:
                kernel.CloseHandle(handle)
            psutil.Process(pid).resume()

        def cpu_time(self):
            account = Accounting()
            if not kernel.QueryInformationJobObject(self.handle, JOB_ACCOUNTING, ctypes.byref(account), ctypes.sizeof(account), None):
                raise ctypes.WinError(ctypes.get_last_error())
            return (account.user_time + account.kernel_time) / 10_000_000

        def stop(self):
            kernel.TerminateJobObject(self.handle, 1)

        def close(self):
            kernel.CloseHandle(self.handle)

@dataclass(frozen=True)
class Limits:
    time_s: float | None = None
    output_bytes: int = 1048576

    def __post_init__(self):
        if self.time_s is not None and (not math.isfinite(self.time_s) or self.time_s <= 0):
            raise ValueError("Лимит времени должен быть положительным конечным числом")
        if self.output_bytes <= 0:
            raise ValueError("Лимит вывода должен быть положительным")

@dataclass(frozen=True)
class RunResult:
    status: str
    stdout: bytes
    stderr: bytes
    wall_s: float
    cpu_s: float | None
    returncode: int | None
    detail: str
    limit: str | None = None

class Capture:
    def __init__(self, pipe, limit, overflow=None):
        self.data = bytearray()
        self.error = None
        self.thread = threading.Thread(target=self.read, args=(pipe, limit, overflow), daemon=True)
        self.thread.start()

    def read(self, pipe, limit, overflow):
        try:
            with pipe:
                while True:
                    chunk = pipe.read1(65536)
                    if not chunk:
                        break
                    remaining = limit - len(self.data)
                    self.data.extend(chunk[:remaining])
                    if overflow is not None and len(chunk) > remaining:
                        overflow.set()
                        break
        except OSError as error:
            self.error = error

class PosixUsage:
    def __init__(self, process):
        self.pid = process.pid
        self.known = {}
        self.cpu_s = None

    def sample(self):
        try:
            root = psutil.Process(self.pid)
            processes = [root] + root.children(recursive=True)
        except psutil.NoSuchProcess:
            return
        for child in processes:
            try:
                cpu = child.cpu_times()
                self.known[child.pid] = cpu.user + cpu.system
            except psutil.NoSuchProcess:
                continue
        if self.known:
            self.cpu_s = max(self.cpu_s or 0, sum(self.known.values()))

    def poll(self, process):
        if process.returncode is not None:
            return
        pid, status, usage = os.wait4(process.pid, os.WNOHANG)
        if pid:
            process.returncode = os.waitstatus_to_exitcode(status)
            self.cpu_s = max(self.cpu_s or 0, usage.ru_utime + usage.ru_stime)

def command(path, args):
    if not path.is_file():
        raise FileNotFoundError(f"Не найден файл {path.name}")
    if path.suffix.lower() == ".py":
        return [sys.executable, "-B", "-s", "-X", "utf8", str(path), *args]
    if os.name == "nt" and path.suffix.lower() != ".exe":
        raise ValueError("На Windows поддерживаются программы .py, .cpp и .exe")
    return [str(path), *args]

def worker_env(folder):
    env = {"LANG": "C.UTF-8", "TMPDIR": str(folder), "TEMP": str(folder), "TMP": str(folder)}
    for name in ("SYSTEMROOT", "WINDIR"):
        if name in os.environ:
            env[name] = os.environ[name]
    return env

def stop_group(process, job):
    if job is not None:
        job.stop()
        if process.poll() is None:
            process.kill()
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass

class Runner:
    def __init__(self, limits: Limits):
        self.limits = limits

    def run(self, path: Path, data: bytes, *, args: Sequence[str] = (), wall_only: bool = False) -> RunResult:
        try:
            path = Path(path).resolve()
            toolchain = None
            if path.suffix.lower() == ".cpp":
                path, toolchain = compile_cpp(path)
            with tempfile.TemporaryDirectory(prefix="contest-run-") as folder:
                folder = Path(folder)
                env = worker_env(folder)
                if toolchain is not None:
                    env["PATH"] = str(toolchain)
                return self.execute(command(path, args), data, wall_only, folder, env)
        except (OSError, ValueError, psutil.Error) as error:
            return RunResult("INFRA", b"", b"", 0.0, None, None, str(error))

    def execute(self, argv, data, wall_only, folder, env):
        windows = os.name == "nt"
        job = None
        process = None
        capture_out = None
        capture_err = None
        overflow = threading.Event()
        status = "OK"
        detail = ""
        limit = None
        cpu_s = None
        start = time.perf_counter()
        wall_s = 0.0
        watchdog_s = max(10.0, (self.limits.time_s or 0.0) * 4)
        try:
            if windows:
                job = WindowsJob()
            with tempfile.TemporaryFile(dir=folder) as input_file:
                input_file.write(data)
                input_file.seek(0)
                start = time.perf_counter()
                process = subprocess.Popen(
                    argv, stdin=input_file, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    cwd=folder, env=env, start_new_session=not windows,
                    creationflags=CREATE_SUSPENDED | subprocess.CREATE_NO_WINDOW if windows else 0,
                )
            usage = None
            if job is not None:
                start = time.perf_counter()
                job.attach(process.pid)
            else:
                usage = PosixUsage(process)
            capture_out = Capture(process.stdout, self.limits.output_bytes, overflow)
            capture_err = Capture(process.stderr, 32768)
            while True:
                if job is not None:
                    process.poll()
                    cpu_s = job.cpu_time()
                else:
                    usage.poll(process)
                    if process.returncode is None:
                        usage.sample()
                    cpu_s = usage.cpu_s

                wall_s = time.perf_counter() - start
                elapsed = wall_s if wall_only else cpu_s
                if overflow.is_set():
                    status, limit, detail = "INFRA", "output", "Превышен защитный лимит вывода"
                elif self.limits.time_s is not None and elapsed is not None and elapsed > self.limits.time_s:
                    status, limit, detail = "TLE", "wall" if wall_only else "cpu", "Превышен лимит времени"
                elif process.returncode is None and wall_s > watchdog_s:
                    status, limit, detail = "INFRA", "watchdog", "Сработал защитный тайм-аут по часам"
                if status != "OK" or process.returncode is not None:
                    break
                overflow.wait(0.005)
        except (OSError, ValueError, psutil.Error) as error:
            status, detail = "INFRA", str(error)
        finally:
            if process is not None:
                stop_group(process, job)
                if process.returncode is None:
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        status, detail = "INFRA", "Не удалось остановить процесс"
                        limit = None
                if capture_out is None:
                    process.stdout.close()
                if capture_err is None:
                    process.stderr.close()
            if job is not None:
                job.close()
        for capture in (capture_out, capture_err):
            if capture is not None:
                capture.thread.join(timeout=2)
                if capture.thread.is_alive() or capture.error is not None:
                    if status == "OK":
                        status, detail = "INFRA", "Не удалось дочитать вывод"
        if status == "OK":
            if overflow.is_set():
                status, limit, detail = "INFRA", "output", "Превышен защитный лимит вывода"
            elif process.returncode != 0:
                status, detail = "RE", f"Программа завершилась с кодом {process.returncode}"
        stdout = bytes(capture_out.data) if capture_out is not None else b""
        stderr = bytes(capture_err.data) if capture_err is not None else b""
        returncode = process.returncode if process is not None else None
        return RunResult(status, stdout, stderr, wall_s, cpu_s, returncode, detail, limit)

cpp_lock = threading.Lock()
cpp_cache = {}
cpp_workspace = None

def find_cxx():
    configured = os.environ.get("CXX", "").strip()
    if configured:
        name = configured.strip('"')
        found = shutil.which(name)
        if found is None:
            raise FileNotFoundError(f"Компилятор из CXX недоступен: {name}")
    else:
        found = shutil.which("g++") or shutil.which("clang++")
        if found is None:
            raise FileNotFoundError("Для C++ нужен g++ или clang++ в PATH либо полный путь к компилятору в CXX")
    found = Path(found).absolute()
    if os.name == "nt" and found.suffix.lower() != ".exe":
        raise ValueError("CXX должен указывать на исполняемый файл компилятора .exe")
    return found

def build_cpp(path, cxx, root):
    folder = Path(tempfile.mkdtemp(prefix="build-", dir=root))
    exe = folder / ("solution.exe" if os.name == "nt" else "solution")
    flags = ["-std=gnu++17", "-O2"]
    stem = cxx.stem.lower()
    static = os.name == "nt" and (stem == "g++" or stem.startswith("g++-") or "-g++" in stem)
    env = worker_env(folder)
    env["PATH"] = os.pathsep.join((str(cxx.parent), os.environ.get("PATH", os.defpath)))
    for name in ("INCLUDE", "LIB", "LIBPATH", "SDKROOT", "DEVELOPER_DIR"):
        if name in os.environ:
            env[name] = os.environ[name]
    runner = Runner(Limits(time_s=60))
    argv = [str(cxx), *flags, str(path), "-o", exe.name]
    if static:
        argv.insert(1, "-static")
    result = runner.execute(argv, b"", True, folder, env)
    if result.status == "RE" and b"<cstdint>" in result.stderr:
        argv[-3:-3] = ["-include", "cstdint"]
        result = runner.execute(argv, b"", True, folder, env)
    if static and result.status == "RE" and (b"cannot find -l" in result.stderr or b"attempted static link" in result.stderr):
        del argv[1]
        static = False
        result = runner.execute(argv, b"", True, folder, env)
    if result.status == "OK" and exe.is_file():
        toolchain = cxx.resolve().parent if os.name == "nt" and not static else None
        return exe, toolchain, ""
    message = (result.stderr or result.stdout).decode("utf-8", "replace").strip()
    message = message.replace(str(path), path.name).replace(str(folder), "<сборка>")
    detail = result.detail if result.status != "OK" else "Исполняемый файл не создан"
    if message:
        detail += "\n" + message[:1600]
    return None, None, f"Не удалось скомпилировать {path.name}. {detail}"

def compile_cpp(path):
    global cpp_workspace
    if not path.is_file():
        raise FileNotFoundError(f"Не найден файл {path.name}")
    cxx = find_cxx()
    with cpp_lock:
        digest = hashlib.sha256(path.read_bytes()).digest()
        version = (path, digest, cxx, cxx.stat().st_mtime_ns)
        if version not in cpp_cache:
            if cpp_workspace is None:
                cpp_workspace = tempfile.TemporaryDirectory(prefix="contest-cpp-")
            build = build_cpp(path, cxx, cpp_workspace.name)
            if hashlib.sha256(path.read_bytes()).digest() != digest:
                raise OSError(f"Файл {path.name} изменился во время компиляции")
            cpp_cache[version] = build
        exe, toolchain, detail = cpp_cache[version]
    if detail:
        raise ValueError(detail)
    return exe, toolchain
