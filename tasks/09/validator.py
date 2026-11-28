import re
import sys
s = sys.stdin.buffer.read(1000001)
if len(s) > 1000000:
    exit(1)
a = s.splitlines()
if not a or re.fullmatch(rb"[+]?[0-9]+", a[0].strip()) is None:
    exit(1)
try:
    n = int(a[0])
except ValueError:
    exit(1)
if not 1 <= n <= 10 ** 6 or len(a) != n + 1:
    exit(1)
r = re.compile(rb"[+-]?[0-9]{1,5000}")
for i in range(1, n + 1):
    if r.fullmatch(a[i].strip()) is None:
        exit(1)