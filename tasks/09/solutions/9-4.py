n=int(input())
fib={1,2}
fbb={1,2}
a=1
b=1
c=2
d=2
mod1=1000000009
mod2=1000000007
for i in range(10000):
    a,c=c,(a+c)%mod1
    b,d=d,(b+d)%mod2
    fib.add(c)
    fbb.add(d)
for j in range(n):
    s=input()
    l=len(s)
    a=0
    b=0
    for i in range(l):
        m=int(s[i])
        k=l-1-i
        c=((((10**100)%mod1)**(k//100))%mod1)*(10**(k%100))
        a=(a+c*m)%mod1
        c=((((10**100)%mod2)**(k//100))%mod2)*(10**(k%100))
        b=(b+c*m)%mod2
    if a in fib and b in fbb:
        print("Yes")
    else:
        print("No")