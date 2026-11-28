import re
import sys
r = re.compile(rb"[+-]?[0-9]+")

def f(s):
    a = s.split()
    if len(a) != 2 or any(r.fullmatch(x) is None for x in a):
        exit(1)
    try:
        return tuple(map(int, a))
    except ValueError:
        exit(1)

def g(i):
    while p[i] != i:
        p[i] = p[p[i]]
        i = p[i]
    return i

a = sys.stdin.buffer.read().splitlines()
if len(a) < 2:
    exit(1)
n, m = f(a[0])
if not 2 <= n <= 10 ** 5 or not 1 <= m <= 10 ** 5 or len(a) != m + 2:
    exit(1)
p = list(range(n + 1))
s = [1] * (n + 1)
k = n
for i in range(1, m + 1):
    x, y = f(a[i])
    if not 1 <= x <= n or not 1 <= y <= n or x == y:
        exit(1)
    x, y = g(x), g(y)
    if x != y:
        if s[x] < s[y]:
            x, y = y, x
        p[y] = x
        s[x] += s[y]
        k -= 1
x, y = f(a[-1])
if k != 1 or not 1 <= x <= n or not 1 <= y <= n or x == y:
    exit(1)