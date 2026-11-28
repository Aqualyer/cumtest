n, m = map(int, input().split())
dp = [[0 for _ in range(m + 1)] for __ in range(n)]
objects = list(zip(map(int, input().split()), map(int, input().split())))
for i in range(n):
    if i > 0:
        for j in range(m + 1):
            dp[i][j] = dp[i - 1][j]
    for j in range(m, -1, -1):
        if dp[i][j] != 0 and j + objects[i][0] <= m:
            dp[i][j + objects[i][0]] = max(dp[i][j] + objects[i][1],
                                           dp[i][j + objects[i][0]])
    try:
        dp[i][objects[i][0]] = max(dp[i][objects[i][0]], objects[i][1])
    except:
        print(100)
        exit()
print(max(dp[-1]))