n, m = map(int, input().split())
ingots = [int(x) for x in input().split()]
costs = [int(x) for x in input().split()]
data = [(ingots[i], costs[i]) for i in range(n)]
dp = [0] + [-1] * m

for pair in data:
    for i in range(m - pair[0], -1, -1):
        if dp[i] != -1 and dp[i] + pair[1] >= dp[i + pair[0]]:
            dp[i + pair[0]] = dp[i] + pair[1]

print(max(dp[1:]))