import hashlib
import random
from io import BytesIO


def integer(x, label):
    if type(x) is not int:
        raise ValueError(label)
    return x


def copies(x, cap):
    n = integer(x, "Число повторов должно быть целым")
    if n < 0 or n > cap:
        raise ValueError("Недопустимое число повторов")
    return n


def token(x):
    if type(x) is int:
        return str(x).encode("ascii")
    if isinstance(x, str) and x and not any(c.isspace() for c in x):
        return x.encode("utf-8")
    raise ValueError("Токен должен быть целым числом или строкой без пробелов")


def line_bytes(line, i, cap):
    a = []
    size = 0
    for x in line:
        if not isinstance(x, dict):
            b = token(x)
        elif "value" in x or "cycle" in x:
            n = copies(x.get("repeat"), cap)
            c = x.get("cycle", [x.get("value")])
            if not isinstance(c, list) or not c:
                raise ValueError("В cycle нужен непустой список токенов")
            b = b" ".join(token(y) for y in c)
            if n * (len(b) + 1) > cap + 1:
                raise ValueError("Вход превышает лимит размера")
            b = ((b + b" ") * n).rstrip(b" ")
        elif "range" in x:
            r = x["range"]
            if not isinstance(r, list) or len(r) not in (2, 3):
                raise ValueError("Для range нужно начало, конец и необязательный шаг")
            r = range(*(integer(y, "Параметры range должны быть целыми") for y in r))
            if len(r) > (cap - size + 1) // 2:
                raise ValueError("Вход превышает лимит размера")
            values = bytearray()
            for y in r:
                if values:
                    values.extend(b" ")
                values.extend(str(y).encode("ascii"))
                if len(values) > cap - size:
                    raise ValueError("Вход превышает лимит размера")
            b = bytes(values)
        elif "index_offset" in x:
            b = token(i + integer(x["index_offset"], "Смещение должно быть целым"))
        else:
            raise ValueError("Неизвестный элемент шаблона")
        if b:
            size += len(b) + bool(a)
            if size > cap:
                raise ValueError("Вход превышает лимит размера")
            a.append(b)
    return b" ".join(a) + b"\n"


def render(candidate, cap):
    if isinstance(candidate, str):
        candidate = {"stdin": candidate}
    if not isinstance(candidate, dict):
        raise ValueError("Кандидат должен содержать stdin или rows")
    s = candidate.get("stdin")
    if isinstance(s, str):
        b = s.encode("utf-8")
        if len(b) > cap:
            raise ValueError("Вход превышает лимит размера")
        return b
    rows = candidate.get("rows")
    if not isinstance(rows, list):
        raise ValueError("Кандидат должен содержать строку stdin или список rows")
    result = BytesIO()
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("line"), list):
            raise ValueError("У строки шаблона должен быть список line")
        n = copies(row.get("repeat", 1), cap)
        line = row["line"]
        if n == 0:
            continue
        if any(isinstance(x, dict) and "index_offset" in x for x in line):
            start = integer(row.get("start", 0), "Начальный индекс должен быть целым")
            for i in range(start, start + n):
                left = cap - result.tell()
                b = line_bytes(line, i, left)
                if len(b) > left:
                    raise ValueError("Вход превышает лимит размера")
                result.write(b)
        else:
            left = cap - result.tell()
            b = line_bytes(line, 0, left)
            if n * len(b) > left:
                raise ValueError("Вход превышает лимит размера")
            result.write(b * n)
    return result.getvalue()


def schema_inputs(schema, seed, count, cap):
    if not schema or count <= 0:
        return
    rows = schema.get("rows")
    if rows is None:
        rows = [{"fields": schema["fields"]}]
    fields = [field for row in rows for field in row["fields"]]
    rnd = random.Random(seed)
    seen = set()
    for i in range(count * 4 + len(fields) * 2 + 5):
        values = []
        if i >= 5 + len(fields) * 2:
            mode = rnd.randrange(5)
        else:
            mode = i
        for j, field in enumerate(fields):
            lo = field.get("min")
            hi = field.get("max")
            if lo is None:
                lo = min(-10, hi) if hi is not None else -10
            if hi is None:
                hi = max(10, lo)
            if mode == 0:
                x = min(max(1, lo), hi)
            elif mode == 1:
                x = lo
            elif mode == 2:
                x = hi
            elif mode == 3:
                x = (lo + hi) // 2
            elif mode == 4:
                x = rnd.randrange(lo, hi + 1)
            else:
                x = min(max(1, lo), hi)
                if (mode - 5) // 2 == j:
                    x = (lo, hi)[(mode - 5) % 2]
            values.append(x)
        recipe = []
        dimensions = {}
        j = 0
        for row in rows:
            fields_in_row = row["fields"]
            k = len(fields_in_row)
            line = values[j:j + k]
            j += k
            c = row.get("count", 1)
            n = row.get("repeat", 1)
            if c == 1 and n == 1:
                dimensions.update((f["name"], x) for f, x in zip(fields_in_row, line))
            if isinstance(c, str):
                c = dimensions[c]
            if isinstance(n, str):
                n = dimensions[n]
            if c != 1:
                if k == 1:
                    f = fields_in_row[0]
                    lo = f.get("min")
                    hi = f.get("max")
                    if i % 3 != 0 and lo is not None and hi is not None and 1 < c <= hi - lo + 1:
                        if i % 3 == 1:
                            line = [{"range": [lo, lo + c]}]
                        else:
                            line = [{"range": [hi, hi - c, -1]}]
                    else:
                        line = [{"value": line[0], "repeat": c}]
                else:
                    line = [{"cycle": line, "repeat": c}]
            recipe.append({"line": line, "repeat": n})
        try:
            data = render({"rows": recipe}, cap)
        except (ValueError, OverflowError):
            continue
        key = hashlib.sha256(data).digest()
        if key in seen:
            continue
        seen.add(key)
        yield data
        if len(seen) == count:
            break
