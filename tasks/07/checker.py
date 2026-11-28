import re
import sys
with open(sys.argv[1], "rb") as f:
    n = int(f.readline())
    a = list(map(int, f.readline().split()))
with open(sys.argv[2], "rb") as f:
    b = f.read().split()
r = re.compile(rb"[+-]?[0-9]+")
if len(b) != n * n or any(r.fullmatch(s) is None for s in b):
    exit(1)
try:
    b = list(map(int, b))
except ValueError:
    exit(1)
for i in range(n):
    if b[i * n + i] != 0 or sum(b[i * n:(i + 1) * n]) != a[i]:
        exit(1)
    for j in range(i + 1, n):
        x, y = b[i * n + j], b[j * n + i]
        if not 0 <= x <= 2 or not 0 <= y <= 2 or x + y != 2:
            exit(1)