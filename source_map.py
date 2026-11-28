import ast
from functools import lru_cache


FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)
LOOP = (ast.For, ast.AsyncFor, ast.While)
IO = {"input", "read", "readline", "readlines", "print", "write", "writelines"}


def call_name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return ""


def role(node):
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return "импорты"
    if isinstance(node, ast.If):
        return "ветвление"
    if isinstance(node, LOOP):
        return "перебор"
    if isinstance(node, (ast.Try, ast.Match, ast.With, ast.AsyncWith, ast.ClassDef)):
        return "блок"
    calls = {call_name(n.func) for n in ast.walk(node) if isinstance(n, ast.Call)} & IO
    if calls & {"input", "read", "readline", "readlines"}:
        return "ввод"
    if calls & {"print", "write", "writelines"} or isinstance(node, ast.Return):
        return "вывод"
    return "вычисления"


def leaves_branch(body):
    for n in body:
        if isinstance(n, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
            return True
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and call_name(n.value.func) in ("exit", "quit"):
            return True
    return False


@lru_cache(maxsize=32)
def code_map(source):
    lines = source.splitlines()
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return [{"first": 1, "last": len(lines), "scope": "модуль", "kind": "исходник", "code": source}], []

    blocks = []

    def add(first, last, scope, kind):
        if first > last:
            return
        if blocks and kind in ("импорты", "ввод", "вывод", "вычисления"):
            p = blocks[-1]
            if p["kind"] == kind and p["scope"] == scope and p["last"] + 1 == first:
                p["last"] = last
                return
        blocks.append({"first": first, "last": last, "scope": scope, "kind": kind})

    def split(body, first, last, scope):
        for n in body:
            if isinstance(n, FUNCTION) and n.body[0].lineno > n.lineno:
                start = n.body[0].lineno
                name = n.name if scope == "модуль" else scope + "." + n.name
                add(first, start - 1, name, "объявление функции")
                split(n.body, start, n.end_lineno, name)
            else:
                add(first, n.end_lineno, scope, role(n))
            first = n.end_lineno + 1
        add(first, last, scope, "комментарии и пробелы")

    split(tree.body, 1, len(lines), "модуль")
    for b in blocks:
        b["code"] = "\n".join(lines[b["first"] - 1:b["last"]])

    checks = []
    for n in ast.walk(tree):
        if isinstance(n, ast.If):
            condition = ast.get_source_segment(source, n.test) or ""
            checks.append({"line": n.lineno, "condition": condition, "exits": leaves_branch(n.body)})
    checks.sort(key=lambda c: c["line"])
    return blocks, checks


def unmatched_guards(reference, solution):
    existing = {"".join(c["condition"].casefold().split()) for c in solution}
    return [
        {"line": c["line"], "condition": c["condition"]}
        for c in reference
        if c["exits"] and c["condition"] and "".join(c["condition"].casefold().split()) not in existing
    ]
