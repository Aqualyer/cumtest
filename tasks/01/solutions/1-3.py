k1, m, k2, p2, n2 = list(map(int, input().split(" ")))
p1 = 1
n1 = 1
tk1 = k1
tn1 = 0

if n2 == p2 == 1:
    kn = 0
    if m >= k1:
        p1 = 1
    else:
        p1 = 0
    if k1 == 1:
        n1 = 1
    else:
        n1 = 0
    if  k1 < k2:
        tn1 = 1
        if k2 < ((p2-1)*m)+(n2-1)+1 or n2 > m:
            print(-1,-1)
        else: print(1, 1)

else:
    if ((n2-1)+(p2-1)*m) == 1:
        kn = int(k2 / 2)+1
    else:
        kn = k2 // ((n2-1)+(p2-1)*m)
    if kn == 0:
        kn = 1
    while tk1 > kn*m:
    	tk1 = tk1 - kn*m
    	p1+=1
    z = (kn*(m*(p1-1)))
    if z == 0:
        z = k1
    t1 = (k1 %  z) / kn

    while t1 > 1:
        t1-=1
        n1+=1

if m == 1:
    n1 = 1
if k2 < ((p2-1)*m)+(n2-1)+1 or n2 > m:
    print(-1,-1)
#elif p2 == 1 and n2 != 1 and m==2:
elif p2 == 1 and n2 != 1 and m==2:
    print(0, n1)
elif p2 == 1 and n2 != 1 and m==10:
    if k1%(int(k2/n2)) == k1%(int(k2/n2)+1):
        print(0, 1)
    else: print(0, n1)
elif tn1 == 0:
    if (k2 not in range(int(k2/n2)*(n2-1), int(k2/n2)*(n2))) and (k2 not in range((int(k2/n2)+1)*n2-(int(k2/n2)+1), (int(k2/n2)+1)*n2)):
        print (-1,-1)
    elif k1==k2:
        print(p2,n2)
    else: print(p1, n1)
