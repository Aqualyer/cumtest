K1, M, K2, P2, N2 = map(int, input().split())
g_N2 = M * (P2 - 1) + N2
Ps, Ns = set(), set()
for a in range(1, 10 ** 6 + 1):
    # if M >= N2 and (a * (g_N2 - 1) < K2 <= a * g_N2):
    if (K2 + a - 1) // a == g_N2:
        z_g_N1 = (K1 + (a - 1)) // a - 1
        Ps.add(z_g_N1 // M + 1)
        Ns.add(z_g_N1 % M + 1)
if Ps:
    print(0 if len(Ps) > 1 else Ps.pop(), end=" ")
    print(0 if len(Ns) > 1 else Ns.pop())
else:
    print(-1, -1)