n = int(input())
lst = list(map(int, input().split()))
best_total = float("inf")
ost = n
best = n
total = 0

filled = 0
for i in range(30, -1, -1):
    loc_best = float("inf")
    ind = i
    for j in range(i, -1, -1):
        if 2 ** (j) / lst[j] <= loc_best:
            loc_best = 2 ** (j) / lst[j]
            ind = j
    total = (ost // lst[ind]) * (2 ** (ind))
    if (ost % lst[ind]) == 0:
        if total + filled < best_total:
            best_total = total + filled


    else:
        if (ost // lst[ind] + 1) * (2 ** (ind)) < best_total:
            best_total = (ost // lst[ind] + 1) * (2 ** (ind)) + filled


    filled += (ost // lst[ind]) * (2 ** (ind))
    ost = (ost % lst[ind])

if ost == 0 and filled < best_total:
    best_total = filled

print(best_total)