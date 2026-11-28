import re
import sys
a = sys.stdin.buffer.read().splitlines()
if len(a) != 2:
    exit(1)
a, b = [s.split() for s in a]
r = re.compile(rb"[+-]?[0-9]+")
if len(a) != 1 or r.fullmatch(a[0]) is None or any(r.fullmatch(s) is None for s in b):
    exit(1)
try:
    n = int(a[0])
    b = list(map(int, b))
except ValueError:
    exit(1)
if not 1 <= n <= 100 or len(b) != n:
    exit(1)
s = 0
for i in range(n):
    x = b[n - i - 1]
    if not 0 <= x <= 2 * (n - 1) or (i > 0 and x < b[n - i]):
        exit(1)
    s += x
    if s < i * (i + 1):
        exit(1)
if s != n * (n - 1):
    exit(1)