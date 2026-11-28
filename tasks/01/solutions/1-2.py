k1, m, k2, p2, n2 = map(int, input().split())

z = 300
cnt1 = 0
z_l = []
p1_l = []
n1_l = []

while k2<=(p2-1)*m*z+n2*z:
    
    if (p2-1)*m*z+(n2-1)*z<k2:
        cnt1+=1
        z_l.append(z)
    z-=1

cnt2 = 0

if cnt1>0:
    for z in z_l:
        p1_l.append(int(k1%(m*z)>0) + k1//(m*z))


        n = int(k1%z>0) + (k1 - m*z*(int(k1%(m*z)>0) + k1//(m*z) - 1))//z
        if n>0:
            n1_l.append(n)
        else:
            n1_l.append(1)

if cnt1 == 0 or n2>m:
    
    print(-1,-1)
    
else:
    
    if len(set(p1_l))==1 and len(set(n1_l))==1:
        
        print(p1_l[0],n1_l[0])
        
    elif len(set(p1_l))>1 and len(set(n1_l))==1:
        
        print(0,n1_l[0])
        
    elif len(set(p1_l))==1 and len(set(n1_l))>1:
        
        print(p1_l[0],0)
        
    else:
        
        print(0,0)