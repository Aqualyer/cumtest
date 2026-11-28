m = int(input())
a = sorted([[int(e), i] for i, e in enumerate(input().split())], key=lambda x: [x[0] * 2 ** (30 - x[1]), -x[1]])
start = (m // a[0][1]) * a[0][0]
m %= a[0][1]
dp = list(range(start, start + m + 1))
for t, p in a[1:]:
    if t >= a[0][1]:
        continue
    price = 2 ** p
    for j in range(1, m + 1):
        dp[j] = min(dp[max(0, j - t)] + price, dp[j])
print(dp[m])