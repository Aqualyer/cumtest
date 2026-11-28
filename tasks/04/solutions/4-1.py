n, m = map(int, input().split())
mas = list(map(int, input().split()))
cost = list(map(int, input().split()))


mx = 0

curr = [0] + [-1] * m

for w, c in zip(mas, cost):
    for i in range(m, -1, -1):
        if curr[i] != -1:
            if i + w <= m and curr[i + w] == -1:
                curr[i + w] = curr[i] + c
                if curr[i + w] > mx:
                    mx = curr[i + w]

print(mx)