import sys


sys.set_int_max_str_digits(5001)

n = int(input())

fb1, fb2 = 1, 0
st = {}

for i in range(n):
    tmp = int(input())
    if tmp not in st:
        st[tmp] = []
    st[tmp].append(i)

cou = 0
ans = [0 for i in range(n)]
cur = 1
cur_val = 10

while cur <= 5000:
    temp = fb1 + fb2
    fb2 = fb1
    fb1 = temp
    if fb1 in st:
        for i in st[fb1]:
            ans[i] = 1 
            cou += 1
    if cou == n:
        break

    if fb1 >= cur_val:
        cur += 1
        cur_val *= 10

for i in ans:
    print('Yes' if i == 1 else 'No')