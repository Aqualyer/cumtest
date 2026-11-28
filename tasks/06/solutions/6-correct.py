import sys

data = list(map(int, sys.stdin.buffer.read().split()))
m = data[0]
a = data[1:32]

b = [0] * 30
b[0] = a[0]
for i in range(1, 30):
    b[i] = max(a[i], 2 * b[i - 1])

pref = [0] * 31
for i in range(30):
    pref[i + 1] = pref[i] + b[i]

need = m
ans = 0

for i in range(29, -1, -1):
    if pref[i] < need:
        ans += 1 << i
        need -= b[i]
        if need <= 0:
            break

print(ans)