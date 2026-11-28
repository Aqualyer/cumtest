import math
import re
from pathlib import Path
from tempfile import TemporaryDirectory

from runner import Limits, Runner


INTEGER = re.compile(rb"[+-]?[0-9]+")
FLOAT = re.compile(rb"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def integer_key(s):
    t = s.lstrip(b"+-").lstrip(b"0")
    if s.startswith(b"-") and t:
        return b"-" + t
    return t


def traceback(run):
    return run.stderr.startswith(b"Traceback (most recent call last):")


class Judge:
    def __init__(self, task, input_bytes):
        self.task = task
        lim = task.limits
        self.wall_only = lim["time_mode"] == "wall"
        self.runner = Runner(Limits(lim["time_s"], lim["output_bytes"]))
        self.helper = Runner(Limits(15, max(1048576, min(input_bytes * 2, 32 * 1048576))))

    def valid(self, data):
        valid, reason = self.task.validate_input(data)
        if valid is False or self.task.validator is None:
            return valid, reason
        r = self.helper.run(self.task.validator, data, wall_only=True)
        if r.status == "OK":
            return True, ""
        if r.status == "RE" and r.returncode == 1 and not traceback(r):
            return False, r.stderr.decode("utf-8", "replace")[:300] or "Валидатор отклонил вход"
        return None, "Ошибка валидатора: " + describe(r)

    def run(self, path, data):
        return self.runner.run(path, data, wall_only=self.wall_only)

    def compare(self, data, expected, actual):
        checker = self.task.checker
        if checker is not None:
            with TemporaryDirectory(prefix="contest-checker-") as d:
                paths = [Path(d) / name for name in ("input.in", "actual.out", "expected.out")]
                for p, b in zip(paths, (data, actual, expected)):
                    p.write_bytes(b)
                r = self.helper.run(checker, b"", args=tuple(str(p) for p in paths), wall_only=True)
            if r.status == "OK":
                return "OK", ""
            if r.status == "RE" and r.returncode == 1 and not traceback(r):
                return "WA", (r.stderr or r.stdout).decode("utf-8", "replace")[:300]
            return "INFRA", "Ошибка чекера: " + describe(r)
        mode = self.task.comparison
        if mode == "exact":
            if expected == actual:
                return "OK", ""
            return "WA", "Вывод различается побайтно"
        a = actual.split()
        b = expected.split()
        n = self.task.output_tokens
        if n is not None and len(a) != n:
            return "WA", f"Ожидалось {n} токенов, получено {len(a)}"
        if mode == "integers":
            if any(INTEGER.fullmatch(s) is None for s in a):
                return "WA", "Ожидались целые числа"
            a = [integer_key(s) for s in a]
            b = [integer_key(s) for s in b]
        if mode == "floats":
            if any(FLOAT.fullmatch(s) is None for s in a):
                return "WA", "Ожидались вещественные числа"
            a = [float(s) for s in a]
            b = [float(s) for s in b if FLOAT.fullmatch(s)]
            if any(not math.isfinite(x) for x in a):
                return "WA", "Вывод содержит число за пределами конечного диапазона"
            if len(a) == len(b) and all(math.isclose(x, y, abs_tol=self.task.abs_tol, rel_tol=self.task.rel_tol) for x, y in zip(a, b)):
                return "OK", ""
            return "WA", "Числа различаются за пределами допуска"
        if a == b:
            return "OK", ""
        return "WA", "Ответ отличается от эталона"

    def time_limit_confirmed(self, limit):
        lim = self.task.limits
        return lim["confirm_time_limit"] and lim["time_s"] is not None and limit == lim["time_mode"]


def describe(r):
    details = [r.status]
    if r.returncode is not None:
        details.append(f"код {r.returncode}")
    if r.detail:
        details.append(r.detail)
    if r.stderr:
        details.append(r.stderr.decode("utf-8", "replace")[:300])
    return ", ".join(details)
