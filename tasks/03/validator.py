import re
import sys

def numbers(s):
    a = s.split()
    if any(not x.isdigit() for x in a):
        raise ValueError("Ожидались целые числа")
    return list(map(int, a))

def read_input(s):
    a = s.splitlines()
    if not a:
        raise ValueError("Пустой ввод")
    n = numbers(a[0])
    if len(n) != 1 or not 1 <= n[0] <= 1000:
        raise ValueError("Количество файлов должно быть от 1 до 1000")
    n = n[0]
    if len(a) != n + 3:
        raise ValueError("Число строк не соответствует количеству файлов")
    names = a[1:n + 1]
    if any(re.fullmatch(rb"[a-z]{1,2000}", s) is None for s in names):
        raise ValueError("Имя файла должно содержать от 1 до 2000 строчных латинских букв")
    if len(set(names)) != n:
        raise ValueError("Имена файлов должны различаться")
    k = numbers(a[n + 1])
    if len(k) != 1 or not 1 <= k[0] <= 10:
        raise ValueError("Количество запросов должно быть от 1 до 10")
    q = numbers(a[n + 2])
    if len(q) != k[0] or any(not 1 <= x <= n for x in q):
        raise ValueError("Ожидались ровно k номеров файлов от 1 до N")
    return names, [x - 1 for x in q]

if __name__ == "__main__":
    try:
        read_input(sys.stdin.buffer.read())
    except ValueError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
