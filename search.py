import hashlib
import json
from collections import Counter, deque
from zipfile import BadZipFile, ZipFile

from candidates import render, schema_inputs
from judge import Judge, describe
from model import ModelError, ModelResponseError


MAX_QWEN_ROUNDS = 10


def preview(b, cap=220):
    s = b[:cap].decode("utf-8", "replace")
    if len(b) > cap:
        s += "…"
    return s


def run_info(r):
    return {
        "status": r.status,
        "stdout": preview(r.stdout),
        "stderr": preview(r.stderr),
        "returncode": r.returncode,
        "wall_s": r.wall_s,
        "cpu_s": r.cpu_s,
        "limit": r.limit,
        "detail": r.detail,
    }


class Search:
    def __init__(self, task, options):
        self.task = task
        self.options = options
        self.judge = Judge(task, options.input_bytes)
        self.seen = set()
        self.calibration = {}
        self.model_mode = False
        self.found = {}
        self.review = {}
        self.events = []
        self.notes = []
        self.qwen_response_errors = []
        self.counts = Counter()
        self.rounds_by_solution = {}
        self.feedback = {name: deque(maxlen=5) for name in task.solutions}
        self.on_found = None
        self.api_failed = False

    def done(self):
        return (not self.options.replay and len(self.found) == len(self.task.solutions)) or self.exhausted()

    def exhausted(self):
        count = self.counts["search_inputs"] if self.model_mode else len(self.seen)
        return self.options.max_tests is not None and count >= self.options.max_tests

    def keep(self, name, data, event):
        info = event["targets"][name]
        status = info["verdict"]
        if name in self.found or status in ("OK", "INFRA"):
            return
        if event["valid"] is not True:
            note = "Допустимость входа не подтверждена"
        elif status not in self.task.accepted_verdicts:
            note = "Вердикт не входит в список зачётных для задачи"
        elif status == "TLE" and not self.judge.time_limit_confirmed(info["limit"]):
            note = "Локальное превышение, параметры площадки не подтверждены"
        else:
            note = ""
        result = {
            "verdict": status,
            "source": event["source"],
            "reason": note,
            "input": event["input"],
            "sha256": event["sha256"],
            "reference": event["reference"],
            "actual": info,
        }
        if event.get("hypothesis"):
            result["hypothesis"] = event["hypothesis"]
        if note:
            self.review.setdefault(name, (data, result))
        else:
            self.found[name] = (data, result)
            self.review.pop(name, None)
            print(f"  {name}: {status} ({event['source']})", flush=True)
            if self.on_found is not None:
                self.on_found()

    def check(self, data, source, *, example=None, target=None, reason="", calibration=False, restored=False):
        cap = self.options.input_bytes
        if len(data) > cap:
            self.counts["large_input"] += 1
            if example is not None:
                raise ValueError("Пример из условия превышает --input-bytes")
            return
        key = hashlib.sha256(data).hexdigest()
        if key in self.seen and example is None:
            self.counts["duplicates"] += 1
            if target is not None:
                cached = self.calibration.pop(key, None)
                if cached is not None:
                    e = {**cached, "source": source, "calibration": False, "reused_from": cached["source"], "hypothesis": reason}
                    self.events.append(e)
                    for name in e["targets"]:
                        self.keep(name, data, e)
                self.feedback[target].append({"stdin": preview(data), "result": "Этот вход уже проверяли"})
            return
        if not calibration and not restored and self.exhausted() and key not in self.seen:
            if example is not None:
                raise ValueError("--max-tests меньше количества примеров")
            return
        self.seen.add(key)
        if not calibration and not restored:
            self.counts["search_inputs"] += 1
        e = {
            "source": source,
            "input": preview(data),
            "input_bytes": len(data),
            "sha256": key,
            "targets": {},
        }
        if reason:
            e["hypothesis"] = reason
        if calibration:
            e["calibration"] = True
            self.calibration[key] = e
        self.events.append(e)
        valid, explanation = self.judge.valid(data)
        if example is not None and valid is None and self.task.validator is None:
            valid = True
            explanation = "Пример из условия"
        e["valid"] = valid
        e["validation"] = explanation
        if valid is False:
            self.counts["invalid"] += 1
            if target is not None:
                self.feedback[target].append({"stdin": preview(data), "result": explanation})
            if example is not None:
                raise ValueError("Валидатор отклонил пример: " + explanation)
            return
        if valid is None:
            self.counts["unverified_input"] += 1

        ref = self.judge.run(self.task.reference, data)
        self.counts["reference_runs"] += 1
        e["reference"] = run_info(ref)
        if ref.status == "OK":
            expected = ref.stdout
            if example is not None and example.stdout is not None:
                expected = example.stdout.encode("utf-8")
            status, detail = self.judge.compare(data, expected, ref.stdout)
        else:
            status, detail = ref.status, describe(ref)
        if status != "OK":
            e["reference_check"] = {"status": status, "detail": detail}
            self.counts["reference_failed"] += 1
            if target is not None:
                self.feedback[target].append({"stdin": preview(data), "result": "Эталон не прошёл проверку: " + detail})
            if example is not None:
                raise ValueError("Эталон не прошёл пример: " + detail)
            return

        for name, path in self.task.solutions.items():
            if name in self.found and example is None and not self.options.replay:
                continue
            r = self.judge.run(path, data)
            self.counts["solution_runs"] += 1
            if r.status == "OK":
                if r.stdout == ref.stdout:
                    status, detail = "OK", ""
                else:
                    status, detail = self.judge.compare(data, ref.stdout, r.stdout)
            else:
                status, detail = r.status, describe(r)
            info = run_info(r)
            info.update({"verdict": status, "judgement": detail})
            e["targets"][name] = info
            self.counts[status] += 1
            feedback = {
                "stdin": preview(data, 160),
                "reference": preview(ref.stdout, 120),
                "actual": preview(r.stdout, 120),
                "result": status if not detail else status + ", " + detail.replace(str(path), path.name)[:180],
                "seconds": round(r.wall_s, 4),
                "cpu_seconds": None if r.cpu_s is None else round(r.cpu_s, 4),
            }
            if reason:
                feedback["hypothesis"] = reason[:200]
            self.feedback[name].append(feedback)
            if not calibration:
                self.keep(name, data, e)

    def seeds(self, paths, calibration):
        for p in dict.fromkeys(paths):
            if self.done():
                break
            try:
                with ZipFile(p) as z:
                    for info in z.infolist():
                        if self.done():
                            break
                        if info.filename not in self.task.solutions:
                            continue
                        if info.file_size > self.options.input_bytes:
                            self.counts["large_input"] += 1
                            continue
                        self.check(z.read(info), f"{p.name}/{info.filename}", calibration=calibration)
            except (BadZipFile, OSError, ValueError, RuntimeError) as e:
                self.notes.append(f"Не удалось прочитать {p.name}: {e}")

    def generate(self):
        o = self.options
        generator = self.task.generator
        if generator is not None and not self.done() and o.generated > 0:
            r = self.judge.helper.run(generator, b"", args=(str(o.seed), str(o.generated)), wall_only=True)
            if r.status != "OK":
                self.notes.append("Генератор не завершился: " + describe(r))
            else:
                for row in r.stdout.splitlines()[:o.generated]:
                    if self.done():
                        break
                    try:
                        data = render(json.loads(row), o.input_bytes)
                    except (ValueError, OverflowError, RecursionError) as e:
                        self.notes.append("Кандидат генератора пропущен: " + str(e))
                        continue
                    self.check(data, generator.name)
        for data in schema_inputs(self.task.input_schema, o.seed, o.generated, o.input_bytes):
            if self.done():
                break
            self.check(data, "Границы и случайные тесты по схеме")

    def ask(self, model):
        o = self.options
        for name in self.task.solutions:
            phase = "boundaries"
            per_request = o.per_request
            for i in range(1, o.rounds + 1):
                if self.done():
                    return
                if name in self.found:
                    break
                label = "границы" if phase == "boundaries" else "блоки кода"
                print(f"  Qwen, {name}, раунд {i} — {label}", flush=True)
                try:
                    self.rounds_by_solution[name] = i
                    self.counts[f"qwen_{phase}_requests"] += 1
                    feedback = [{"round": i, "phase": phase, "tested_inputs": self.counts["search_inputs"]}, *self.feedback[name]]
                    proposals = model.propose(self.task, name, feedback, per_request)
                except ModelResponseError as e:
                    self.counts["qwen_response_errors"] += 1
                    self.qwen_response_errors.append({
                        "solution": name,
                        "phase": phase,
                        "round": i,
                        "max_candidates": per_request,
                        "code": e.code,
                        "finish_reason": e.finish_reason,
                        "path": e.path,
                        "detail": str(e),
                    })
                    self.notes.append(f"{name}, раунд {i}, {label}: {e}")
                    if e.code == "length":
                        per_request = max(1, per_request // 2)
                        self.feedback[name].append({
                            "result": "Умести ответ в лимит: используй компактные rows и короткий reason",
                        })
                    elif e.code != "schema_unsupported":
                        self.feedback[name].append({"result": str(e)})
                    continue
                except (ModelError, OSError, UnicodeError) as e:
                    self.notes.append(f"{name}: {e}")
                    self.api_failed = True
                    return
                for candidate in proposals:
                    if self.done():
                        break
                    try:
                        data = render(candidate, o.input_bytes)
                    except (ValueError, OverflowError, RecursionError) as e:
                        self.counts["bad_candidates"] += 1
                        self.feedback[name].append({"result": str(e)})
                        continue
                    phase = "blocks"
                    self.check(data, f"Qwen, раунд {i}", target=name, reason=candidate["reason"][:500])
            if name not in self.found and self.rounds_by_solution.get(name) == o.rounds:
                print(f"  {name}: за {o.rounds} раундов контртест не найден", flush=True)

    def prepare(self, model, restored=()):
        self.model_mode = model is not None
        for example in self.task.examples:
            data = example.stdin.encode("utf-8")
            self.check(data, "Пример из условия", example=example, calibration=self.model_mode)
        paths = list(self.options.seed_archive)
        if self.task.seed_archive is not None:
            paths.insert(0, self.task.seed_archive)
        self.seeds(paths, self.model_mode)
        for name, data in restored:
            if self.done():
                break
            self.check(data, "Qwen, предыдущий запуск", target=name, restored=True)

    def find(self, model):
        if self.options.replay:
            return
        if self.model_mode:
            self.ask(model)
        else:
            self.generate()

    def run(self, model):
        self.prepare(model)
        self.find(model)

    def report(self):
        return {
            "task": self.task.name,
            "accepted_verdicts": self.task.accepted_verdicts,
            "limits": self.task.limits,
            "test_count": len(self.seen),
            "counters": dict(self.counts),
            "rounds_by_solution": self.rounds_by_solution,
            "found": {name: result for name, (_, result) in self.found.items()},
            "review": {name: result for name, (_, result) in self.review.items()},
            "missing": [name for name in self.task.solutions if name not in self.found],
            "notes": self.notes,
            "qwen_response_errors": self.qwen_response_errors,
            "runs": self.events,
        }
