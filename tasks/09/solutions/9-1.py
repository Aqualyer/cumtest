from math import sqrt
n=int(input())
for a in range(n):
    num=int(input())
    if ((sqrt(5*(num**2)+4))%1==0 or (sqrt(5*(num**2)-4))%1==0) and num>0:
        print('Yes')
    else:
        print('No')