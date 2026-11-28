import sys
from pathlib import Path
from validator import read_input

def blocks(s, k):
    a = s.split()
    ans = []
    i = 0
    for j in range(k):
        if i == len(a) or not a[i].isdigit():
            raise ValueError(f"В блоке {j + 1} ожидалось число нажатий")
        n = int(a[i])
        i += 1
        if i + n > len(a):
            raise ValueError(f"В блоке {j + 1} не хватает нажатий")
        ans.append(a[i:i + n])
        i += n
    if i != len(a):
        raise ValueError("После последнего блока остался лишний вывод")
    return ans

def move(names, p, a):
    n = len(names)
    i = 0
    while i < len(a):
        s = a[i]
        i += 1
        if s == b"up":
            p = (p - 1) % n
        elif s == b"down":
            p = (p + 1) % n
        elif s == b"Alt":
            j = i
            while i < len(a) and len(a[i]) == 1 and a[i] in b"abcdefghijklmnopqrstuvwxyz":
                i += 1
            if j == i:
                raise ValueError("После Alt ожидалась последовательность букв")
            s = b"".join(a[j:i])
            for j in range(n):
                x = (p + j) % n
                if names[x].startswith(s):
                    p = x
                    break
        else:
            raise ValueError("Ожидалась клавиша up, down или Alt")
    return p

try:
    inp, actual, expected = map(Path, sys.argv[1:])
    names, q = read_input(inp.read_bytes())
    b = blocks(expected.read_bytes(), len(q))
    s = actual.read_bytes()
except (OSError, ValueError) as e:
    print(e, file=sys.stderr)
    sys.exit(2)

try:
    a = blocks(s, len(q))
    p = 0
    for i in range(len(q)):
        if len(a[i]) != len(b[i]):
            raise ValueError(f"В блоке {i + 1} число нажатий не равно минимуму")
        p = move(names, p, a[i])
        if p != q[i]:
            raise ValueError(f"В блоке {i + 1} курсор не попал на нужный файл")
except ValueError as e:
    print(e, file=sys.stderr)
    sys.exit(1)
