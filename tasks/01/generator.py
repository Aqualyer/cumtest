import json
import random
import sys
r = random.Random(int(sys.argv[1]))
n = int(sys.argv[2])
b = 10 ** 6
for i in range(n):
    if i % 6 == 0:
        m = r.randint(1, 8)
        p2 = r.randint(1, 6)
        n2 = m + 1
        x = r.randint(1, 30)
        k2 = ((p2 - 1) * m + n2 - 1) * x + r.randint(1, x)
        a = [k2, m, k2, p2, n2]
    elif i % 6 == 1:
        m = r.randint(2, 6)
        k2 = r.randint(2, 8)
        k1 = r.randint(max(m, k2) + 1, m * k2)
        a = [k1, m, k2, 1, 1]
    elif i % 6 == 2:
        m = r.randint(1, 8)
        p2 = r.randint(1, 8)
        n2 = r.randint(1, m)
        x = r.randint(1000, 10000)
        k2 = ((p2 - 1) * m + n2) * x
        a = [r.randint(1, m * x), m, k2, p2, n2]
    elif i % 6 == 3:
        m = r.choice([1, 2, 3, 10, 60])
        x = r.choice([1, 2, 3, 10, 60, 1000, 100000])
        f = r.randint(1, min(b // x, 64))
        p2 = (f - 1) // m + 1
        n2 = (f - 1) % m + 1
        k2 = r.choice([(f - 1) * x + 1, f * x])
        k1 = min(b, max(1, k2 + r.choice([-1, 0, 1])))
        a = [k1, m, k2, p2, n2]
    elif i % 6 == 4:
        a = [1] * 5
        a[r.randrange(5)] = r.choice([1, 2, b - 1, b])
    else:
        d = r.choice([3, 10, 100, 1000, b])
        a = [r.randint(1, d) for j in range(5)]
    print(json.dumps(" ".join(map(str, a)) + "\n"))