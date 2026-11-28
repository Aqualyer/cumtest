n = int(input())
events = []
for i in range(n):
    a, b, c, d = map(int, input().split())
    t1 = a * 60 + b
    t2 = c * 60 + d
    if t1 < t2:
        events.append((t1, -1))
        events.append((t2, 1))
    elif t1 > t2:
        events.append((0, -1))
        events.append((t1, 1))
        events.append((t2, -1))
        events.append((23 * 60 + 60, 1))
    else:
        events.append((0, -1))
        events.append((23 * 60 + 60, 1))
events.sort()

cnt = 0
start = 0
ans = 0
for t, event in events:
    if cnt == n:
        ans += t - start
    cnt -= event
    start = t
print(ans)