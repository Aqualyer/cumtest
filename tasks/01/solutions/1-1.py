k1, m, k2, p2, n2 = map(int, input().split())
if (m * (p2 - 1) + n2) > k2:
    print(-1, -1)
elif (n2 + m * (p2 - 1)) == 1:
    p1 = 1 if k2 * m >= k1 else 0  
    if m == 1:
        print(p1, 1)
    else:
        print(p1, 0)
else:
    flat_on_floor = k2 // (n2 + m * (p2 - 1)) + 1
    flat_on_entrance = flat_on_floor * m
    p1 = (k1 // flat_on_entrance) + 1
    n1 = (k1 - flat_on_entrance * (p1 - 1)) // flat_on_floor + 1
    print(p1, n1)