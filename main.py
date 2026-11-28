import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from tempfile import NamedTemporaryFile, mkdtemp
from types import SimpleNamespace
from zipfile import BadZipFile, ZIP_DEFLATED, ZipFile, ZipInfo

from model import CHAT_PROMPT, Model, ModelError, ModelResponseError, task_context
from search import MAX_QWEN_ROUNDS, Search
from task_spec import load_task, write_template


ROOT = Path(__file__).resolve().parent
TASKS = ROOT / "tasks"
DEMO = TASKS / "01" / "task.json"
RESULTS = ROOT / "results"
NAME = re.compile(r"[1-9][0-9]*-[1-9][0-9]*[.]in")


def count(s):
    n = int(s)
    if n < 0:
        raise argparse.ArgumentTypeError("Требуется неотрицательное число")
    return n


def positive(s):
    n = count(s)
    if n == 0:
        raise argparse.ArgumentTypeError("Требуется положительное число")
    return n


def qwen_rounds(s):
    n = positive(s)
    if n > MAX_QWEN_ROUNDS:
        raise argparse.ArgumentTypeError(f"Максимум {MAX_QWEN_ROUNDS} раундов на решение")
    return n


def windows_file_lock(error):
    return os.name == "nt" and getattr(error, "winerror", None) in (5, 32, 33)


def write_result(path, data, archive=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", delete=False) as f:
        p = Path(f.name)
    try:
        if archive:
            with ZipFile(p, "w") as z:
                for name in sorted(data):
                    z.writestr(ZipInfo(name), data[name], compress_type=ZIP_DEFLATED)
        else:
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for delay in (0.05, 0.1, 0.2, 0.4, 0.8, 1.0):
            try:
                p.replace(path)
                return
            except OSError as e:
                if not windows_file_lock(e):
                    raise
                time.sleep(delay)
        p.replace(path)
    finally:
        try:
            p.unlink(missing_ok=True)
        except OSError as e:
            if not windows_file_lock(e):
                raise


def client_call(client, command, *args):
    p = client.resolve()
    if not p.is_file():
        raise ValueError(f"Официальный клиент не найден: {p}")
    env = os.environ.copy()
    key = env.get("TEAM_API_KEY")
    if key:
        env["HACK_TOKEN"] = key
    return subprocess.call([sys.executable, str(p), command, *args], env=env)


def submit(path, client, key=None):
    p = path.resolve()
    if p.name == "local-tests.zip":
        raise ValueError("Архив локальной отладки. Для сдачи собери tests.zip в режиме Qwen")
    with ZipFile(p) as z:
        names = z.namelist()
        if not names or len(names) != len(set(names)) or any(NAME.fullmatch(n) is None for n in names):
            raise ValueError("В корне ZIP должны быть уникальные файлы вида 1-1.in")
    if key is None:
        with p.open("rb") as f:
            key = hashlib.file_digest(f, "sha256").hexdigest()
    return client_call(client, "submit", str(p), "--key", key)


def check_chat_reply(search, cases, output):
    results = []
    for name, text in cases.items():
        data = text.encode("utf-8")
        n = len(search.events)
        search.check(data, "Диалог с Qwen", target=name)
        if len(search.events) == n:
            continue
        event = search.events[-1]
        checks = {
            key: {"verdict": r["verdict"], "stdout": r["stdout"]}
            for key, r in event["targets"].items()
        }
        result = {
            "предложен для": name,
            "вход": event["input"],
            "проверка входа": event["validation"],
            "эталон": event.get("reference", {}).get("stdout"),
            "решения": checks,
        }
        if "reference_check" in event:
            result["ошибка эталона"] = event["reference_check"]["detail"]
        results.append(result)
        summary = ", ".join(f"{key} {r['verdict']}" for key, r in checks.items())
        if not summary:
            summary = result.get("ошибка эталона") or event["validation"]
        print(f"Проверка {name} — {summary}")
    if results and search.found:
        path = output / "tests.zip"
        write_result(path, {name: data for name, (data, _) in search.found.items()}, archive=True)
        print(f"Проверенные тесты: {path.resolve()}")
    if results and search.review:
        path = output / "needs-review.zip"
        write_result(path, {name: data for name, (data, _) in search.review.items()}, archive=True)
        print(f"Кандидаты для ручной проверки: {path.resolve()}")
    return results


def chat(o):
    task = load_task(o.task)
    model = Model()
    context = task_context(task)
    context["reference_file"] = task.reference.name
    context["solution_files"] = {
        name: {"file": p.name, "code": p.read_text(encoding="utf-8-sig")}
        for name, p in task.solutions.items()
    }
    messages = [
        {"role": "system", "content": CHAT_PROMPT},
        {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
    ]
    output = o.output or RESULTS / "chat" / task.path.parent.name
    search = Search(task, SimpleNamespace(input_bytes=8 * 1048576, max_tests=300, replay=True))
    print(f"{task.name} — диалог с Qwen. Для выхода введи exit.")
    print("Чтобы подготовить файлы контртестов, введи /tests и нужные имена решений.")
    for p in (task.reference, *task.solutions.values()):
        print("Загружен:", p.name)
    while True:
        try:
            q = input("Ты: ")
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if q.strip().lower() == "exit":
            return 0
        if not q.strip():
            continue
        command, *arguments = q.split(maxsplit=1)
        generate_tests = command == "/tests"
        if generate_tests:
            q = arguments[0] if arguments else "Подготовь файлы для решений из solution_files."
        messages.append({"role": "user", "content": q})
        try:
            if generate_tests:
                try:
                    cases = model.chat_tests(messages, task.solutions)
                except ModelResponseError as e:
                    if e.code != "schema_unsupported":
                        raise
                    print(e, file=sys.stderr)
                    cases = model.chat_tests(messages, task.solutions)
                answer = json.dumps(cases, ensure_ascii=False)
            else:
                answer = model.complete(messages)
        except ModelError as e:
            messages.pop()
            print(e, file=sys.stderr)
            continue
        messages.append({"role": "assistant", "content": answer})
        print("ИИ:", answer)
        if model.last_tokens is not None:
            print("Токены:", model.last_tokens)
        results = check_chat_reply(search, cases, output) if generate_tests else []
        if results:
            messages.append({"role": "user", "content": "Локальная проверка: " + json.dumps(results, ensure_ascii=False)})


def read_zip_tests(path, recorded, input_bytes=None):
    tests = {}
    if not recorded:
        return tests
    with ZipFile(path) as z:
        known = set(z.namelist())
        for name, result in recorded.items():
            if name not in known or (input_bytes is not None and z.getinfo(name).file_size > input_bytes):
                continue
            data = z.read(name)
            if hashlib.sha256(data).hexdigest() == result["sha256"]:
                tests[name] = data
    return tests


def resume_tests(report_path, archive_path, review_path, names, input_bytes):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if report.get("mode") != "qwen":
        raise ValueError("Для --resume нужен предыдущий отчёт конкурсного запуска с Qwen")
    previous = {}
    kept_found = {}
    kept_review = {}
    kept_reports = []
    for task in report["tasks"]:
        solutions = task["found"].keys() | set(task["missing"])
        if solutions.isdisjoint(names):
            kept_reports.append(task)
            kept_found.update(task["found"])
            kept_review.update(task.get("review", {}))
            continue
        if any(names.get(n) != task["task"] for n in solutions):
            raise ValueError("Настройки задачи отличаются от настроек в предыдущем отчёте")
        previous.update({n: r for n, r in task["found"].items() if r["source"].startswith("Qwen")})
    tests = read_zip_tests(archive_path, previous, input_bytes)
    if previous and not tests:
        raise ValueError("В ZIP не найдены тесты, соответствующие предыдущему отчёту")
    saved = read_zip_tests(archive_path, kept_found)
    review = read_zip_tests(review_path, kept_review)
    if len(saved) != len(kept_found) or len(review) != len(kept_review):
        raise ValueError("ZIP и отчёт по остальным задачам расходятся. Сначала заверши предыдущий запуск")
    return tests, saved, review, kept_reports


def run(o):
    contest = not o.offline and not o.replay
    if o.submit and not contest:
        raise ValueError("--submit доступен при конкурсном запуске с Qwen")
    if o.resume and not contest:
        raise ValueError("--resume доступен при конкурсном запуске с Qwen")
    if not contest and o.max_tests is None:
        o.max_tests = 300
    skipped = []
    if o.all:
        if o.tasks:
            raise ValueError("Укажи либо --all, либо отдельные задачи")
        paths = sorted(TASKS.glob("*/task.json"), key=lambda p: (p != DEMO, p.parent.name))
        tasks = []
        for p in paths:
            try:
                tasks.append(load_task(p))
            except (OSError, ValueError) as e:
                name = str(p.parent.relative_to(ROOT))
                skipped.append({"task": name, "reason": str(e)})
                print(f"  Пропуск {name} — {e}", flush=True)
        if not tasks:
            raise ValueError("В папке tasks пока нет задач с условием и файлами решений")
    else:
        tasks = [load_task(p) for p in (o.tasks or [DEMO])]
    model = None
    if contest:
        model = Model()
        model.hint = o.hint
    names = {}
    for task in tasks:
        common = names.keys() & task.solutions.keys()
        if common:
            raise ValueError("В разных задачах повторяются имена для ZIP: " + ", ".join(sorted(common)))
        names.update(dict.fromkeys(task.solutions, task.name))
    prefix = "" if contest else "local-"
    output = o.output
    archive_name = prefix + "tests.zip"
    review_name = prefix + "needs-review.zip"
    report_name = prefix + "report.json"
    archive_path = output / archive_name
    review_path = output / review_name
    report_path = output / report_name
    seed_paths = [p.resolve() for p in o.seed_archive]
    seed_paths.extend(task.seed_archive for task in tasks if task.seed_archive is not None)
    if archive_path.resolve() in seed_paths or review_path.resolve() in seed_paths:
        raise ValueError("Входной и выходной ZIP совпадают. Укажи другую папку через --output")

    searches = [Search(task, o) for task in tasks]
    total = len(names)
    kept_found = {}
    kept_review = {}
    kept_reports = []
    errors = 0
    interrupted = False

    def save():
        nonlocal output
        found = {**kept_found, **{n: data for s in searches for n, (data, _) in s.found.items()}}
        review = {**kept_review, **{n: data for s in searches for n, (data, _) in s.review.items()}}
        report = {
            "found": len(found),
            "total": total,
            "model_requests": model.requests if model is not None else 0,
            "model_tokens": model.tokens if model is not None else {"prompt": 0, "completion": 0},
            "mode": "qwen" if contest else "replay" if o.replay else "offline",
            "interrupted": interrupted,
            "tasks": kept_reports + [s.report() for s in searches],
            "skipped": skipped,
        }

        def write(folder):
            write_result(folder / archive_name, found, archive=True)
            write_result(folder / review_name, review, archive=True)
            write_result(folder / report_name, report)

        try:
            write(output)
        except OSError as e:
            if not windows_file_lock(e):
                raise
            recovery = Path(mkdtemp(prefix=output.name + "-recovery-", dir=output.parent))
            write(recovery)
            output = recovery
            print(f"  Windows удерживает файл. Дальше сохраняю результаты в {output.resolve()}", flush=True)
        return len(found), len(review)

    if o.resume:
        previous, kept_found, kept_review, kept_reports = resume_tests(report_path, archive_path, review_path, names, o.input_bytes)
        total += sum(len(t["found"]) + len(t["missing"]) for t in kept_reports)
        print(f"Перепроверяю тесты прошлого запуска: {len(previous)}", flush=True)
        try:
            for s in searches:
                restored = [(n, previous[n]) for n in s.task.solutions if n in previous]
                s.prepare(model, restored)
        except KeyboardInterrupt:
            print("Остановлено при перепроверке. Сохранён предыдущий результат.", flush=True)
            return 130

    try:
        for s in searches:
            task = s.task
            print(task.name, flush=True)
            if contest:
                s.on_found = save
            try:
                if not o.resume:
                    s.prepare(model)
                s.find(model)
                errors += int(s.api_failed)
            except (OSError, UnicodeError, ValueError) as e:
                s.notes.append(str(e))
                errors += 1
                if not contest:
                    s.found.clear()
                    s.review.clear()
            print(f"  Контртестов: {len(s.found)}/{len(task.solutions)}, кандидатов: {len(s.seen)}", flush=True)
            if contest:
                pending = [n for n in task.solutions if n not in s.found]
                if pending:
                    print("  Осталось: " + ", ".join(pending), flush=True)
            for note in s.notes:
                print("  " + note, flush=True)
    except KeyboardInterrupt:
        interrupted = True
        print("\nПоиск остановлен. Сохраняю результат.", flush=True)

    found, review = save()
    archive_path = output / archive_name
    print(f"Итого: {found}/{total}. ZIP: {archive_path.resolve()}")
    if review:
        print(f"Кандидаты для ручной проверки: {(output / review_name).resolve()}")
    print(f"Отчёт: {(output / report_name).resolve()}", flush=True)
    if interrupted:
        return 130
    if o.submit:
        if not found:
            raise ValueError("Для отправки нужен хотя бы один проверенный контртест")
        if errors:
            raise ValueError("Есть ошибка прогона задачи. Проверь отчёт перед отправкой")
        return submit(archive_path, o.client)
    return 1 if errors else 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Поиск контртестов для хак-контеста")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("chat", help="Открыть диалог с Qwen")
    c.add_argument("task", type=Path, nargs="?", default=DEMO)
    c.add_argument("--output", type=Path, help="Папка для контртестов из диалога")
    c = sub.add_parser("init", help="Создать JSON-шаблон для задачи")
    c.add_argument("task", type=Path)
    c.add_argument("--from", dest="source", type=Path)
    c.add_argument("--number", type=positive, default=1, help="Номер задачи для имён файлов в ZIP")
    c = sub.add_parser("run", help="Найти и проверить контртесты")
    c.add_argument("tasks", type=Path, nargs="*", help="Папки задач или файлы task.json")
    c.add_argument("--all", action="store_true", help="Запустить все заполненные задачи из tasks")
    c.add_argument("--offline", action="store_true", help="Без запросов к Qwen")
    c.add_argument("--replay", action="store_true", help="Прогнать готовые примеры и ZIP через все решения")
    c.add_argument("--seed-archive", action="append", type=Path, default=[])
    c.add_argument("--seed", type=int, default=42)
    c.add_argument("--generated", type=count, default=80)
    c.add_argument("--rounds", type=qwen_rounds, default=MAX_QWEN_ROUNDS, help="Раунды Qwen на одно решение (1–10, по умолчанию 10)")
    c.add_argument("--per-request", type=positive, default=8)
    c.add_argument("--hint", default="", help="Дополнительная подсказка Qwen для этого запуска")
    c.add_argument("--max-tests", type=positive, help="Ограничить число проверяемых входов")
    c.add_argument("--resume", action="store_true", help="Продолжить по ZIP и отчёту из выходной папки")
    c.add_argument("--input-bytes", type=positive, default=8 * 1048576)
    c.add_argument("--output", type=Path, default=RESULTS)
    c.add_argument("--submit", action="store_true", help="Отправить полученный ZIP официальным клиентом")
    c.add_argument("--client", type=Path, default=ROOT / "client.py")
    c = sub.add_parser("submit", help="Отправить готовый ZIP официальным клиентом")
    c.add_argument("archive", type=Path)
    c.add_argument("--client", type=Path, default=ROOT / "client.py")
    c.add_argument("--key")
    c = sub.add_parser("status", help="Узнать статус посылки")
    c.add_argument("id")
    c.add_argument("--client", type=Path, default=ROOT / "client.py")
    o = p.parse_args(argv)
    try:
        if o.command == "chat":
            return chat(o)
        if o.command == "init":
            write_template(o.task, o.source, o.number)
            print(o.task.resolve())
            return 0
        if o.command == "run":
            return run(o)
        if o.command == "submit":
            return submit(o.archive, o.client, o.key)
        return client_call(o.client, "status", o.id)
    except (BadZipFile, OSError, ValueError) as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
