n = int(input())
times = []
kass = []
balance = 0
res = 0
for i in range(n):
    st_h, st_m, f_h, f_m = map(int, input().split())
    st = st_h * 60 + st_m
    f = f_h * 60 + f_m
    if st == f:
        kass.append((0, 'open'))
    elif st > f:
        kass.append((0, 'open'))
        kass.append((f, 'ose'))
        kass.append((st, 'open'))
    else:
        kass.append((st, 'open'))
        kass.append((f, 'ose'))
        
kass.sort()
start = 0
finish = 0
for el in kass:
    if balance == n:
        res += el[0] - start
    if el[1] == 'ose':
        balance -= 1 
    else:
        balance += 1
    if balance == n:
        start = el[0]
print(res)