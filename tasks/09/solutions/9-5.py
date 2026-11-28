import sys
sys.set_int_max_str_digits(5000)
N = int(input())
array = []
mx = 0
for i in range(N):
    num = input()
    s = 0
    for j in range(len(num)):
        s += int(num[len(num) - j - 1]) * (10 ** j)
    array.append(s)
    mx = max(mx, s)

Fib = []
Fib.append(1)
Fib.append(1)

while Fib[-1] + Fib[-2] <= mx:
    Fib.append(Fib[-1]+Fib[-2])
# print(Fib)


for i in array:
    if i in Fib:
        print("Yes")
    else:
        print("No")