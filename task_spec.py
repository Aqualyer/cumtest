import json
import math
import re
from dataclasses import dataclass
from pathlib import Path

_OUTPUT_BYTES = 1024 * 1024
_COMPARISONS = ("tokens", "exact", "integers", "floats")
_VERDICTS = ("WA", "RE", "TLE")
_SECTIONS = {
    "statement": {"условие", "описание", "описание задачи", "задача", "statement", "description", "problem statement"},
    "input_format": {"ввод", "входные данные", "формат ввода", "формат входных данных", "input", "input format"},
    "output_format": {"вывод", "выходные данные", "формат вывода", "формат выходных данных", "output", "output format"},
    "constraints": {"ограничения", "ограничения и примечания", "примечания", "constraints", "limits", "notes"},
    "examples": {"примеры", "примеры тестов", "examples", "samples", "sample tests"},
}
_EXAMPLES = re.compile(r"(?:пример|пример теста|example|sample|sample test)(?:[ \t]*(?:№|#)?[ \t]*[0-9]+)?[.]?$")
_MARKDOWN_HEADING = re.compile(r"^(#{1,6})[ 	]+(.+?)(?:[ 	]+#+)?$")
_ARCHIVE_NAME = re.compile(r"[1-9][0-9]*-[1-9][0-9]*[.]in")
_INTEGER = re.compile(r"[+-]?[0-9]+")
_RESOURCE = re.compile(r"(?:лимиты первого этапа|ограничение времени|ограничение памяти|time limit|memory limit)(?:\s|:|$)")
_FENCE = re.compile(r"^[ \t]{0,3}(~{3,}|`{3,})(.*)$")


@dataclass(frozen=True, slots=True)
class Example:
    stdin: str
    stdout: str | None


@dataclass(frozen=True, slots=True)
class _Field:
    name: str
    minimum: int | None
    maximum: int | None


@dataclass(frozen=True, slots=True)
class _Row:
    fields: tuple[_Field, ...]
    count: int | str
    repeat: int | str


@dataclass(frozen=True, slots=True)
class Task:
    path: Path
    name: str
    statement: str
    input_format: str
    output_format: str
    constraints: str
    examples: tuple[Example, ...]
    reference: Path
    solutions: dict[str, Path]
    limits: dict
    validator: Path | None
    checker: Path | None
    comparison: str
    output_tokens: int | None
    input_schema: dict | None
    seed_archive: Path | None
    generator: Path | None
    accepted_verdicts: tuple[str, ...]
    abs_tol: float
    rel_tol: float
    source_text: str
    _rows: tuple[_Row, ...]

    def validate_input(self, data: bytes) -> tuple[bool | None, str]:
        if self.input_schema is None:
            return None, "Для задачи не задана схема входных данных"
        try:
            text = data.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
        except UnicodeDecodeError:
            return False, "Вход не в UTF-8"
        lines = text.split("\n")
        if not lines[-1]:
            lines.pop()
        values = {}
        i = 0
        for row in self._rows:
            count = values[row.count] if isinstance(row.count, str) else row.count
            repeat = values[row.repeat] if isinstance(row.repeat, str) else row.repeat
            if count < 0 or repeat < 0:
                return False, "Количество значений или строк отрицательное"
            if repeat > len(lines) - i:
                return False, f"Не хватает строк начиная со строки {i + 1}"
            for j in range(repeat):
                tokens = lines[i].split()
                expected = count * len(row.fields)
                if len(tokens) != expected:
                    return False, f"Строка {i + 1}: ожидалось значений {expected}, получено {len(tokens)}"
                for k, token in enumerate(tokens):
                    field = row.fields[k % len(row.fields)]
                    if _INTEGER.fullmatch(token) is None:
                        return False, f"Строка {i + 1}: {field.name} должно быть целым числом"
                    try:
                        value = int(token)
                    except ValueError:
                        return False, f"Строка {i + 1}: слишком много цифр в {field.name}"
                    if field.minimum is not None and value < field.minimum:
                        return False, f"Строка {i + 1}: {field.name} меньше {field.minimum}"
                    if field.maximum is not None and value > field.maximum:
                        return False, f"Строка {i + 1}: {field.name} больше {field.maximum}"
                    if row.count == 1 and row.repeat == 1:
                        values[field.name] = value
                i += 1
        if i != len(lines):
            return False, f"Лишние строки начиная со строки {i + 1}"
        return True, ""


def _string(data, name, default=""):
    value = data.get(name, default)
    if not isinstance(value, str):
        raise ValueError(f"Поле {name} должно быть строкой")
    return value


def _integer(value, name, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        expected = f"целым числом не меньше {minimum}" if minimum is not None else "целым числом"
        raise ValueError(f"Поле {name} должно быть {expected}")
    return value


def _positive_number(value, name, allow_zero=False):
    if type(value) not in (int, float):
        raise ValueError(f"Поле {name} должно быть числом")
    try:
        number = float(value)
    except OverflowError:
        number = math.inf
    if not math.isfinite(number) or number < 0 or (number == 0 and not allow_zero):
        qualifier = "неотрицательным" if allow_zero else "положительным"
        raise ValueError(f"Поле {name} должно быть конечным {qualifier} числом")
    return number


def _file(folder, value, name, required=False):
    if value is None and not required:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Поле {name} должно содержать путь к файлу")
    path = (folder / value).resolve()
    if not path.is_file():
        raise ValueError(f"Файл из поля {name} не найден: {path}")
    return path


def _limits(value):
    if not isinstance(value, dict):
        raise ValueError("Поле limits должно быть объектом")
    time_s = value.get("time_s")
    output_bytes = value.get("output_bytes")
    time_mode = value.get("time_mode", "cpu")
    confirm_time_limit = value.get("confirm_time_limit", False)
    if time_s is not None:
        time_s = _positive_number(time_s, "limits.time_s")
    if output_bytes is not None:
        output_bytes = _integer(output_bytes, "limits.output_bytes", 1)
    if time_mode not in ("cpu", "wall"):
        raise ValueError('Поле limits.time_mode должно быть "cpu" или "wall"')
    if type(confirm_time_limit) is not bool:
        raise ValueError("Поле limits.confirm_time_limit должно быть true или false")
    return {
        "time_s": time_s,
        "output_bytes": output_bytes if output_bytes is not None else _OUTPUT_BYTES,
        "time_mode": time_mode,
        "confirm_time_limit": confirm_time_limit,
    }


def _schema(value):
    if value is None:
        return ()
    if not isinstance(value, dict) or value.keys() not in ({"fields"}, {"rows"}):
        raise ValueError('В input_schema укажите либо "fields", либо "rows"')
    rows = value.get("rows", [{"fields": value.get("fields")}])
    if not isinstance(rows, list) or not rows:
        raise ValueError("Поле input_schema.rows должно быть непустым списком строк")
    compiled_rows = []
    dimensions = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or row.keys() - {"fields", "count", "repeat"}:
            raise ValueError(f"Некорректное описание строки {i} в input_schema")
        fields = row.get("fields")
        if not isinstance(fields, list) or not fields:
            raise ValueError(f"В строке {i} input_schema нужен непустой список fields")
        count = row.get("count", 1)
        repeat = row.get("repeat", 1)
        for key, dimension in (("count", count), ("repeat", repeat)):
            if isinstance(dimension, str):
                if dimension not in dimensions:
                    raise ValueError(f"Строка {i}: {key} ссылается на неизвестное предыдущее поле {dimension!r}")
            else:
                _integer(dimension, f"input_schema.rows[{i}].{key}", 0)
        compiled_fields = []
        names = set()
        for field in fields:
            if not isinstance(field, dict) or field.keys() - {"name", "min", "max"}:
                raise ValueError(f"Строка {i}: описание поля должно содержать name и, при необходимости, min и max")
            name = field.get("name")
            if not isinstance(name, str) or not name.isidentifier() or name in names or name in dimensions:
                raise ValueError(f"Строка {i}: отсутствует имя поля или имя некорректно либо повторяется: {name!r}")
            minimum = field.get("min")
            maximum = field.get("max")
            if minimum is not None:
                _integer(minimum, f"input_schema.{name}.min")
            if maximum is not None:
                _integer(maximum, f"input_schema.{name}.max")
            if minimum is not None and maximum is not None and minimum > maximum:
                raise ValueError(f"У поля {name} минимум больше максимума")
            compiled_fields.append(_Field(name, minimum, maximum))
            names.add(name)
        if count == 1 and repeat == 1:
            dimensions.update(names)
        compiled_rows.append(_Row(tuple(compiled_fields), count, repeat))
    return tuple(compiled_rows)


def _solutions(folder, values):
    if not isinstance(values, dict) or not values:
        raise ValueError("Передайте в solutions хотя бы одну пару имя.in и путь к решению")
    solutions = {}
    seen = set()
    for name, value in values.items():
        if _ARCHIVE_NAME.fullmatch(name) is None or name.casefold() in seen:
            raise ValueError(f"Некорректное или повторное имя файла в архиве: {name!r}")
        solutions[name] = _file(folder, value, f"solutions.{name}", required=True)
        seen.add(name.casefold())
    return solutions


def _examples(values):
    if not isinstance(values, list):
        raise ValueError("Поле examples должно быть списком")
    examples = []
    for i, value in enumerate(values, 1):
        if not isinstance(value, dict) or not isinstance(value.get("stdin"), str):
            raise ValueError(f"В примере {i} поле stdin должно быть строкой")
        stdout = value.get("stdout")
        if stdout is not None and not isinstance(stdout, str):
            raise ValueError(f"В примере {i} поле stdout должно быть строкой или null")
        examples.append(Example(value["stdin"], stdout))
    return tuple(examples)


def load_task(path: Path) -> Task:
    path = Path(path).resolve()
    if path.is_dir():
        path /= "task.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError) as e:
        raise ValueError(f"Не удалось прочитать задачу {path}: {e}") from e
    if not isinstance(data, dict):
        raise ValueError("JSON задачи должен быть объектом")
    folder = path.parent
    source = _file(folder, data.get("statement_file"), "statement_file")
    if source is not None:
        try:
            content = import_statement(source.read_bytes().decode("utf-8-sig"))
        except (OSError, UnicodeError) as e:
            raise ValueError(f"Не удалось прочитать условие {source}: {e}") from e
        sections = ("statement", "input_format", "output_format", "constraints", "examples")
        for name in sections:
            data.setdefault(name, content[name])
        if not any(data[name] for name in sections):
            raise ValueError(f"Заполни условие в {source.name}")
        data.setdefault("name", content["name"] or folder.name)
        data["source_text"] = content["source_text"]
    comparison = data.get("comparison", "tokens")
    if comparison not in _COMPARISONS:
        raise ValueError(f"Поле comparison должно быть одним из {', '.join(_COMPARISONS)}")
    output_tokens = data.get("output_tokens")
    if output_tokens is not None:
        _integer(output_tokens, "output_tokens", 0)
    accepted = data.get("accepted_verdicts", ["WA", "RE", "TLE"])
    if not isinstance(accepted, list) or not accepted or any(v not in _VERDICTS for v in accepted):
        raise ValueError(f"Укажите accepted_verdicts из списка {', '.join(_VERDICTS)}")
    if len(set(accepted)) != len(accepted):
        raise ValueError("Вердикты в accepted_verdicts не должны повторяться")
    input_schema = data.get("input_schema")
    rows = _schema(input_schema)
    return Task(
        path=path,
        name=_string(data, "name", path.stem),
        statement=_string(data, "statement"),
        input_format=_string(data, "input_format"),
        output_format=_string(data, "output_format"),
        constraints=_string(data, "constraints"),
        examples=_examples(data.get("examples", [])),
        reference=_file(folder, data.get("reference"), "reference", required=True),
        solutions=_solutions(folder, data.get("solutions")),
        limits=_limits(data.get("limits", {})),
        validator=_file(folder, data.get("validator"), "validator"),
        checker=_file(folder, data.get("checker"), "checker"),
        comparison=comparison,
        output_tokens=output_tokens,
        input_schema=input_schema,
        seed_archive=_file(folder, data.get("seed_archive"), "seed_archive"),
        generator=_file(folder, data.get("generator"), "generator"),
        accepted_verdicts=tuple(accepted),
        abs_tol=_positive_number(data.get("abs_tol", 1e-9), "abs_tol", allow_zero=True),
        rel_tol=_positive_number(data.get("rel_tol", 1e-9), "rel_tol", allow_zero=True),
        source_text=_string(data, "source_text"),
        _rows=rows,
    )


def _heading(line):
    line = line.strip()
    heading = _MARKDOWN_HEADING.fullmatch(line)
    if heading:
        line = heading[2]
    return line.strip("*_: ").casefold()


def _section(line):
    heading = _heading(line)
    for key, names in _SECTIONS.items():
        if heading in names:
            return key
    return None


def _sample_heading(line):
    section = _section(line)
    if _heading(line) in ("stdin", "stdout"):
        return _heading(line)
    if section == "input_format":
        return "stdin"
    if section == "output_format":
        return "stdout"
    return None


def _closing_fence(line, marker):
    return line.strip().startswith(marker) and line.strip().rstrip(marker[0]) == ""


def _sample_text(lines):
    return "\n".join(lines) + "\n" if lines else ""


def _read_samples(lines):
    examples = []
    pair = {}
    part = None
    i = 0
    while i < len(lines):
        line = lines[i]
        heading = _heading(line)
        if _EXAMPLES.fullmatch(heading) or _section(line) == "examples":
            if "stdin" in pair:
                examples.append(pair)
            pair = {}
            part = None
            i += 1
            continue
        field = _sample_heading(line)
        if field:
            part = field
            i += 1
            continue
        fence = _FENCE.match(line)
        if fence:
            marker, info = fence.groups()
            j = i + 1
            while j < len(lines) and not _closing_fence(lines[j], marker):
                j += 1
            if j == len(lines):
                break
            field = _sample_heading(info) or part
            if field is None:
                field = "stdout" if "stdin" in pair and "stdout" not in pair else "stdin"
            content = lines[i + 1:j]
            i = j + 1
        elif part:
            j = i
            while j < len(lines) and not _sample_heading(lines[j]) and not _EXAMPLES.fullmatch(_heading(lines[j])) and not _FENCE.match(lines[j]):
                j += 1
            content = lines[i:j]
            while content and not content[0].strip():
                content.pop(0)
            while content and not content[-1].strip():
                content.pop()
            field = part
            i = j
            if not content and i < len(lines) and _FENCE.match(lines[i]):
                continue
        else:
            i += 1
            continue
        if field == "stdin" and "stdin" in pair:
            examples.append(pair)
            pair = {}
        pair[field] = _sample_text(content)
        part = None
    if "stdin" in pair:
        examples.append(pair)
    return examples


def import_statement(text: str) -> dict:
    content = {key: [] for key in _SECTIONS}
    section = "statement"
    name = ""
    marker = None
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip():
            continue
        if _RESOURCE.match(_heading(line)):
            content["constraints"].append(line)
            continue
        title = _MARKDOWN_HEADING.fullmatch(line.strip())
        if title and title[1] == "#" and _section(line) != "statement":
            name = title[2]
            lines = lines[i + 1:]
        else:
            lines = lines[i:]
        break
    else:
        lines = []
    for line in lines:
        if marker:
            content[section].append(line)
            if _closing_fence(line, marker):
                marker = None
            continue
        fence = _FENCE.match(line)
        if fence:
            marker = fence[1]
            content[section].append(line)
            continue
        if section == "examples":
            key = _section(line)
            if key in ("constraints", "statement") and _MARKDOWN_HEADING.fullmatch(line.strip()):
                section = key
            else:
                content[section].append(line)
            continue
        key = _section(line)
        if key:
            section = key
        elif _RESOURCE.match(_heading(line)):
            section = "constraints"
            content[section].append(line)
        elif _EXAMPLES.fullmatch(_heading(line)):
            section = "examples"
            content[section].append(line)
        else:
            content[section].append(line)
    return {
        "name": name,
        "statement": "\n".join(content["statement"]).strip(),
        "input_format": "\n".join(content["input_format"]).strip(),
        "output_format": "\n".join(content["output_format"]).strip(),
        "constraints": "\n".join(content["constraints"]).strip(),
        "examples": _read_samples(content["examples"]),
        "source_text": text,
    }


def write_template(destination: Path, source: Path | None = None, number: int = 1) -> None:
    destination = Path(destination)
    if destination.exists():
        raise FileExistsError(f"Файл задачи уже существует: {destination}")
    source = Path(source) if source is not None else None
    imported = import_statement(source.read_bytes().decode("utf-8-sig")) if source else {}
    data = {
        "name": imported.get("name") or (source.stem if source else destination.parent.name or "Задача"),
        "statement": imported.get("statement", ""),
        "input_format": imported.get("input_format", ""),
        "output_format": imported.get("output_format", ""),
        "constraints": imported.get("constraints", ""),
        "examples": imported.get("examples", []),
        "reference": "solutions/reference.py",
        "solutions": {f"{number}-{i}.in": f"solutions/{number}-{i}.py" for i in range(1, 6)},
        "limits": {
            "time_s": None,
            "output_bytes": None,
            "time_mode": "cpu",
            "confirm_time_limit": False,
        },
        "accepted_verdicts": ["WA", "RE", "TLE"],
        "input_schema": None,
        "comparison": "tokens",
        "output_tokens": None,
        "abs_tol": 1e-9,
        "rel_tol": 1e-9,
        "validator": None,
        "checker": None,
        "seed_archive": None,
        "generator": None,
    }
    if source:
        data["source_text"] = imported["source_text"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8", newline="\n") as file:
        file.write(json.dumps(data, ensure_ascii=False, indent=4) + "\n")
