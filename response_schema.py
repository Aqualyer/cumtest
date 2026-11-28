import json

from jsonschema import Draft202012Validator


def object_schema(properties, required):
    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


INTEGER = {"type": "integer"}
REPEAT = {"type": "integer", "minimum": 0}
STRING = {"type": "string"}
TOKEN = {"anyOf": [INTEGER, {"type": "string", "pattern": r"^\S+$"}]}
LINE_ITEM = {
    "anyOf": [
        *TOKEN["anyOf"],
        object_schema({"value": TOKEN, "repeat": REPEAT}, ["value", "repeat"]),
        object_schema({
            "cycle": {"type": "array", "items": TOKEN, "minItems": 1},
            "repeat": REPEAT,
        }, ["cycle", "repeat"]),
        object_schema({
            "range": {"type": "array", "items": INTEGER, "minItems": 2, "maxItems": 3},
        }, ["range"]),
        object_schema({"index_offset": INTEGER}, ["index_offset"]),
    ],
}
ROW = object_schema({
    "line": {"type": "array", "items": LINE_ITEM},
    "repeat": REPEAT,
    "start": INTEGER,
}, ["line"])

# The contest gateway enforced these branches in live tests. It ignored
# exclusivity expressed as oneOf over required fields on a shared object.
CANDIDATE = {
    "anyOf": [
        object_schema({"reason": STRING, "stdin": STRING}, ["stdin", "reason"]),
        object_schema({
            "reason": STRING,
            "rows": {"type": "array", "items": ROW},
        }, ["rows", "reason"]),
    ],
}


def candidates_schema(count):
    return object_schema({
        "candidates": {"type": "array", "items": CANDIDATE, "maxItems": count},
    }, ["candidates"])


def chat_schema(names):
    return object_schema(dict.fromkeys(names, STRING), [])


class ResponseValidationError(ValueError):
    def __init__(self, message, path="$"):
        self.path = path
        super().__init__(f"{path}: {message}")


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ResponseValidationError(f"повторяющийся ключ {key!r}")
        result[key] = value
    return result


def reject_constant(value):
    raise ResponseValidationError(f"недопустимое значение {value}")


def reject_float(_value):
    raise ResponseValidationError("числовые поля допускают только целые числа без дроби и экспоненты")


def schema_error(error):
    path = error.json_path
    if error.validator == "required":
        missing = [name for name in error.validator_value if name not in error.instance]
        return ResponseValidationError(f"нет обязательных полей {', '.join(missing)}", path)
    if error.validator == "anyOf":
        if isinstance(error.instance, dict):
            matching_branches = [
                i for i, branch in enumerate(error.validator_value)
                if branch.get("required") and branch["required"][0] in error.instance
            ]
            if len(matching_branches) == 1:
                nested = next(e for e in error.context if e.relative_schema_path[0] == matching_branches[0])
                return schema_error(nested)
        if error.schema is CANDIDATE and isinstance(error.instance, dict):
            return ResponseValidationError("нужно ровно одно поле: stdin или rows", path)
        if isinstance(error.instance, str):
            return ResponseValidationError("ожидался непустой токен без пробелов", path)
    details = {
        "additionalProperties": "есть поля, которых нет в схеме",
        "anyOf": "ожидался токен или допустимый шаблон",
        "maxItems": f"допустимо не более {error.validator_value} элементов",
        "minItems": f"нужно не менее {error.validator_value} элементов",
        "minimum": f"ожидалось число не меньше {error.validator_value}",
        "type": f"ожидался тип {error.validator_value}",
    }
    return ResponseValidationError(details.get(error.validator, "значение не соответствует схеме"), path)


def parse_response(text, schema):
    try:
        data = json.loads(
            text,
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=reject_float,
        )
        # JSON can spell a lone UTF-16 surrogate using an escape.
        json.dumps(data, ensure_ascii=False).encode("utf-8")
        error = next(Draft202012Validator(schema).iter_errors(data), None)
    except ResponseValidationError:
        raise
    except json.JSONDecodeError as e:
        raise ResponseValidationError(f"некорректный JSON, строка {e.lineno}, столбец {e.colno}") from None
    except UnicodeEncodeError:
        raise ResponseValidationError("некорректный Unicode") from None
    except (ValueError, RecursionError):
        raise ResponseValidationError("JSON слишком сложный или содержит слишком большое число") from None
    if error is not None:
        raise schema_error(error)
    return data


def normalize_response(text, schema):
    lines = text.strip(" \t\r\n").split("\n")
    if (
        len(lines) >= 3
        and lines[0].strip(" \t\r").lower() in ("```", "```json")
        and lines[-1].strip(" \t\r") == "```"
    ):
        text = "\n".join(lines[1:-1])
    return parse_response(text, schema)


def main():
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description="Преобразовать ответ Qwen в JSON для автоматического поиска")
    parser.add_argument("response", type=Path, help="Файл с исходным ответом Qwen в UTF-8")
    parser.add_argument("--max-candidates", type=int, default=8)
    args = parser.parse_args()
    if args.max_candidates < 1:
        parser.error("--max-candidates должен быть больше нуля")
    try:
        text = args.response.read_text(encoding="utf-8-sig")
        data = normalize_response(text, candidates_schema(args.max_candidates))
    except (OSError, UnicodeError, ResponseValidationError) as e:
        parser.exit(1, f"{e}\n")
    print(json.dumps(data, allow_nan=False, separators=(",", ":")))


if __name__ == "__main__":
    main()
