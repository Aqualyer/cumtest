M = int(input())
w = list(map(int, input().split()))
p = [2**i for i in range(31)]
koef = [[0]*2 for _ in range(31)]
for i in range(31):
    koef[i][0] = p[i]/w[i]
    koef[i][1] = i
koef.sort()
pay = 0
i = 0
while M > 0:
    card = M//w[koef[i][1]]
    pay += p[koef[i][1]]*card
    M -= card*w[koef[i][1]]
    if card == 0:
        min_p = 10**18
        for j in range(31):
            if w[j] >= M and p[j] < min_p:
                min_p = p[j]
                j_s = j
        M -= w[j_s]        
        pay += min_p
    i += 1
print(pay)