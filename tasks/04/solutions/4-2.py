n, mb = map(int, input().split())
m = list(map(int, input().split()))
c = list(map(int, input().split()))
s = [0 for _ in range(mb + 1)]
for i in range(n):
    for j in range(mb, i - 1, -1):
        if (s[j - m[i]] != 0 or j == m[i]) and c[i] + s[j - m[i]] > s[j]:
            s[j] = c[i] + s[j - m[i]]
print(max(s))