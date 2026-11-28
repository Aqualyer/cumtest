def f(x,costs):
    if x == 0:
        return 0
    if len(costs) > 0:
        costsec,i=costs[0]
        a=2**i/costsec
        k=x//a
        delta= x - k*a
        return k*(2**i)+min((2**i),f(delta,costs[1:]))
    return 10**100
m = int(input())
arr = list(map(int, input().split()))
costs = [[2**i/arr[i], i] for i in range(31)]
costs = sorted(costs)
print(int(f(m,costs)))