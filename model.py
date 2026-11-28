import json
import os
from pathlib import Path

from source_map import code_map, unmatched_guards


BASE_URL = "https://hack-contest.hse-hack-club.ru/v1"
MODEL = "Qwen/Qwen3-Coder-Next"

PROMPT = """Предлагай входные тесты для поиска ошибок в одном проверяемом решении.
Даны условие, эталон, проверяемый код и результаты уже выполненных прогонов.
Изучи формат ввода, диапазоны и связи между полями. Предложи разные допустимые входы
согласно этапу поиска. Учитывай все проверки, через которые должен пройти вход.
Для TLE оцени время обоих решений по параметрам из условия.
Назови цикл или рекурсию и условия, при которых растёт число операций.
Для TLE предложи несколько размеров одного худшего случая и учитывай ранний выход.
Результат прогона определит скрипт. Возвращай только JSON следующего вида:
{"candidates":[{"stdin":"1 2 3\\n","reason":"Краткая проверяемая гипотеза"}]}
Для большого входа вместо stdin используй rows:
{"candidates":[{"rows":[{"line":[100000]},{"line":[{"value":0,"repeat":100000}]}],"reason":"..."}]}
line — список токенов (целые числа или строки без пробелов). Внутри line допустимы
{"value":0,"repeat":100000}, {"cycle":[0,1],"repeat":50000} или {"range":[1,100001]}.
range принимает начало, исключённый конец и при необходимости шаг.
Строку можно повторить через {"line":[1,2],"repeat":100000}.
Для цепочки рёбер {"line":[{"index_offset":0},{"index_offset":1}],"start":1,"repeat":99999}
сгенерирует строки 1 2, 2 3 и так далее. Дай до указанного числа кандидатов.
"""

BOUNDARIES = """Этап 1. Дай сначала короткие тесты на границы. Используй минимум, максимум,
равенство и соседние значения (на единицу меньше и больше) там, где они допустимы.
Варьируй существенные поля по одному, затем проверь отношения между зависимыми полями.
В начале проверь условия раннего выхода эталона из reference_only_guards. Если условие
задачи допускает противоречивый набор данных, заставь эталон отвергнуть такой вход.
Одновременно подбери остальные поля так, чтобы проверяемая программа дошла до другой
ветки. Возьми простое значение внутреннего параметра и подставь его в её проверку,
чтобы убедиться, что проход в нужную ветку возможен.
"""

BLOCK_ANALYSIS = """Этап 2. Сравни reference_blocks и solution_blocks по смыслу.
Сопоставь проверки, перебор и формирование результата. Поля first и last — номера
строк включительно. reference_only_guards — подсказка о различиях в тексте условий.
Выбери различие, укажи строки и выпиши условия, при которых поведение разойдётся.
Если предыдущий вход обе программы отвергли, найди дополнительную проверку,
которая скрыла различие. Измени один параметр прошлого входа, чтобы пройти именно
эту проверку и сохранить нужное различие. Если гипотеза исчерпана, выбери другую
ветку или сочетание условий. Избегай повтора уже проверенных входов.
"""

CHAT_PROMPT = """Обсуждай задачу и решения с пользователем. Отвечай обычным текстом.
Когда пользователь просит подготовить файлы контртестов, верни JSON-объект.
Ключи объекта — имена .in из solution_files, значения — полное содержимое входа.
Скрипт проверит эти входы и вернёт результаты в диалог.
"""


class ModelError(ValueError):
    pass


class ModelResponseError(ModelError):
    pass


def token():
    key = os.environ.get("TEAM_API_KEY") or os.environ.get("HACK_TOKEN")
    if not key:
        p = os.environ.get("HACK_TOKEN_FILE")
        if p:
            key = Path(p).read_text(encoding="utf-8-sig").strip()
        else:
            p = Path(__file__).resolve().parent / ".secrets" / "participant.token"
            if p.is_file():
                key = p.read_text(encoding="utf-8-sig").strip()
    return key


def read_json(s):
    s = s.strip()
    if s.startswith("```") and s.endswith("```"):
        s = "\n".join(s.splitlines()[1:-1])
    try:
        return json.loads(s)
    except (ValueError, RecursionError):
        raise ModelResponseError("Qwen вернул ответ, который не удалось прочитать как JSON") from None


def task_context(task, examples=None):
    context = {
        "task": task.name,
        "statement": task.statement,
        "input": task.input_format,
        "output": task.output_format,
        "constraints": task.constraints,
        "limits": task.limits,
        "input_schema": task.input_schema,
        "examples": [{"stdin": e.stdin, "stdout": e.stdout} for e in task.examples[:examples]],
        "reference": task.reference.read_text(encoding="utf-8-sig"),
    }
    if task.source_text and task.source_text.strip() != task.statement.strip() and not all((task.input_format, task.output_format, task.constraints, task.examples)):
        context["original_statement"] = task.source_text
    return context


class Model:
    def __init__(self, model_name=MODEL, max_tokens=2048, base_url=BASE_URL):
        key = token()
        if not key:
            raise ModelError("Укажи TEAM_API_KEY или запусти с --offline")
        try:
            from openai import OpenAI, OpenAIError
        except ImportError:
            raise ModelError("Установи зависимости для работы с Qwen") from None
        self.api_error = OpenAIError
        self.client = OpenAI(base_url=base_url, api_key=key, timeout=45, max_retries=0)
        self.model_name = model_name
        self.max_tokens = max_tokens
        self.requests = 0
        self.tokens = {"prompt": 0, "completion": 0}
        self.last_tokens = None
        self.hint = ""

    def complete(self, messages):
        self.requests += 1
        self.last_tokens = None
        try:
            r = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=self.max_tokens,
            )
        except self.api_error as e:
            status = getattr(e, "status_code", None)
            reason = str(status) if status is not None else type(e).__name__
            raise ModelError(f"Запрос к Qwen завершился ошибкой ({reason})") from None
        if r.usage is not None:
            self.tokens["prompt"] += r.usage.prompt_tokens or 0
            self.tokens["completion"] += r.usage.completion_tokens or 0
            self.last_tokens = r.usage.total_tokens
        if not r.choices:
            raise ModelResponseError("Qwen не вернул ответ")
        return r.choices[0].message.content or ""

    def propose(self, task, name, feedback, count):
        context = task_context(task, 3)
        solution = task.solutions[name].read_text(encoding="utf-8-sig")
        ref_blocks, ref_checks = code_map(context["reference"])
        solution_blocks, solution_checks = code_map(solution)
        phase = feedback[0].get("phase", "boundaries") if feedback else "boundaries"
        context.update({
            "phase": phase,
            "reference_only_guards": unmatched_guards(ref_checks, solution_checks),
            "previous_results": feedback,
            "max_candidates": count,
            "search_hint": self.hint,
        })
        if phase == "blocks":
            context.pop("reference")
            context["reference_blocks"] = ref_blocks
            context["solution_blocks"] = solution_blocks
            prompt = BLOCK_ANALYSIS
        else:
            context["solution"] = solution
            prompt = BOUNDARIES
        data = read_json(self.complete([
            {"role": "system", "content": PROMPT + "\n" + prompt},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ]))
        if isinstance(data, dict):
            data = data.get("candidates")
        if not isinstance(data, list):
            raise ModelResponseError("В ответе Qwen отсутствует список candidates")
        return data[:count]


if __name__ == "__main__":
    import sys

    from main import main

    raise SystemExit(main(["chat", *sys.argv[1:]]))
