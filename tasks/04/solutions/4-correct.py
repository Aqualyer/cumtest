n, m = map(int, input().split())
w = list(map(int, input().split()))
c = list(map(int, input().split()))

arr = [0]+ [-1]*(m)

for i in range(n):
    for j in range(m - w[i], -1, -1):
        if arr[j] != -1:
            x = j + w[i]
            if x < m + 1:
                arr[x] = max(c[i] + arr[j], arr[x])

print(max(arr))