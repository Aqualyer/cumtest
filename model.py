import json
import os
from pathlib import Path


BASE_URL = "https://hack-contest.hse-hack-club.ru/v1"
MODEL = "Qwen/Qwen3-Coder-Next"

PROMPT = """Предлагай входные тесты для поиска ошибок в одном проверяемом решении.
Даны условие, эталон, проверяемый код и результаты уже выполненных прогонов.
Изучи формат ввода, диапазоны и связи между полями. Предложи разные допустимые входы.
Для WA и ошибок запуска ищи конкретную ветку, границу или ошибочную проверку.
Для TLE оцени время обоих решений по параметрам из условия.
Назови цикл или рекурсию и условия, при которых растёт число операций.
Предложи несколько размеров одного и того же худшего случая. Учитывай ранний выход из кода.
Если ответы на предыдущем входе совпали, предложи кандидат для другой ветки или гипотезы.
Если раундов уже несколько, смени подход. Проверь ранние выходы, редкие ветки,
допустимые противоречивые данные и границы зависимых параметров. Избегай повторов.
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
        context.update({
            "solution": task.solutions[name].read_text(encoding="utf-8-sig"),
            "previous_results": feedback,
            "max_candidates": count,
            "search_hint": self.hint,
        })
        data = read_json(self.complete([
            {"role": "system", "content": PROMPT},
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
