fib = set() 
fi = 1
se = 1
mod = 10**9 + 7
for i in range (100000):
     fib.add(se) 
     fi, se = se, (fi + se) % mod
a = int(input()) 
const = (10**10) % mod
for i in range (a):
     b = input()
     an = 0
     for j in range(len(b)):
          s = (len(b) - j - 1) % 10
          mo = (len(b) - j - 1) // 10
          now = ((10**s % mod) * (const**mo % mod)) % mod
          if mo == 0:
               now = (10**s % mod)
          now *= int(b[j])
          an += now
          an %= mod
     if an in fib:
          print("Yes") 
     else:
          print("No")