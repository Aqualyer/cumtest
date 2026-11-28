import json
import os
from pathlib import Path

from response_schema import ResponseValidationError, candidates_schema, chat_schema, normalize_response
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
У каждого кандидата должны быть reason и ровно одно из полей stdin и rows.
В строке stdin экранируй переносы как \\n. Для многострочного входа используй rows,
если текстовый вход слишком длинный. Не добавляй Markdown и пояснения вокруг JSON.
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
Для запроса файлов контртестов в терминале используется команда /tests.
"""

CHAT_TESTS_PROMPT = """Подготовь входы для указанных пользователем решений.
Верни только один JSON-объект без Markdown и пояснений.
Ключи объекта — имена .in из solution_files, значения — полное содержимое входа.
Экранируй переносы в строках как \\n. Если кандидатов нет, верни {}.
"""


class ModelError(ValueError):
    pass


class ModelResponseError(ModelError):
    def __init__(self, message, *, code, finish_reason=None, path=None):
        super().__init__(message)
        self.code = code
        self.finish_reason = finish_reason
        self.path = path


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


def schema_unsupported(error):
    if getattr(error, "status_code", None) not in (400, 422, 501):
        return False
    message = str(error).lower()
    return (
        any(field in message for field in ("response_format", "json_schema"))
        and any(signal in message for signal in (
            "not supported", "does not support", "unsupported", "not implemented",
            "unknown field", "unrecognized", "extra inputs are not permitted",
            "extra fields not permitted",
            "unexpected field", "unexpected keyword", "expected 'json_object'",
            "input should be 'text' or 'json_object'",
        ))
    )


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
        self.use_response_schema = True

    def complete(self, messages):
        return self.request(messages).message.content or ""

    def request(self, messages, response_format=None):
        self.requests += 1
        self.last_tokens = None
        kwargs = {"response_format": response_format} if response_format is not None else {}
        try:
            r = self.client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                max_tokens=self.max_tokens,
                **kwargs,
            )
        except self.api_error as e:
            if response_format is not None and schema_unsupported(e):
                self.use_response_schema = False
                raise ModelResponseError(
                    "Шлюз отклонил json_schema. Следующий запрос будет проверен локально.",
                    code="schema_unsupported",
                ) from None
            status = getattr(e, "status_code", None)
            reason = str(status) if status is not None else type(e).__name__
            raise ModelError(f"Запрос к Qwen завершился ошибкой ({reason})") from None
        if r.usage is not None:
            self.tokens["prompt"] += r.usage.prompt_tokens or 0
            self.tokens["completion"] += r.usage.completion_tokens or 0
            self.last_tokens = r.usage.total_tokens
        if not r.choices:
            raise ModelResponseError("Qwen не вернул ответ", code="empty")
        return r.choices[0]

    def complete_json(self, messages, name, schema):
        response_format = {
            "type": "json_schema",
            "json_schema": {"name": name, "schema": schema, "strict": True},
        } if self.use_response_schema else None
        choice = self.request(messages, response_format)
        finish = choice.finish_reason
        if finish == "length":
            raise ModelResponseError("Qwen достиг лимита токенов", code="length", finish_reason=finish)
        if finish != "stop" or getattr(choice.message, "refusal", None):
            raise ModelResponseError("Qwen не завершил JSON-ответ", code="incomplete", finish_reason=finish)
        try:
            return normalize_response(choice.message.content or "", schema)
        except ResponseValidationError as e:
            raise ModelResponseError(str(e), code="invalid_json", finish_reason=finish, path=e.path) from None

    def chat_tests(self, messages, names):
        return self.complete_json(
            [{"role": "system", "content": CHAT_TESTS_PROMPT}, *messages[1:]],
            "test_files",
            chat_schema(names),
        )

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
        data = self.complete_json([
            {"role": "system", "content": PROMPT + "\n" + prompt},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
        ], "test_candidates", candidates_schema(count))
        return data["candidates"]


if __name__ == "__main__":
    import sys

    from main import main

    raise SystemExit(main(["chat", *sys.argv[1:]]))
