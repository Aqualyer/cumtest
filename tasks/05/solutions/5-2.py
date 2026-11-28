n = int(input())
a = []
for i in range(n):
    x, y, z, w = map(int, input().split())
    if x == z and y == w:
        a.append([0, 1])
        a.append([1440, -1])
    elif x == z and y != w:
        s = min(y, w)
        s1 = max(x, y)
        a.append([x*60+s, 1])
        a.append([x*60+s1, -1])
    elif x < z:
        a.append([x*60+y, 1])
        a.append([z*60+w, -1])
    elif x > z:
        a.append([x*60+y, 1])
        a.append([1440, -1])
        a.append([0, 1])
        a.append([z*60+w, -1])
a.sort()
a.append([0, 0])
c = m = 0
for i in range(len(a)):
    c += a[i][1]
    if c == n:
        m += a[i+1][0]-a[i][0]
print(m)