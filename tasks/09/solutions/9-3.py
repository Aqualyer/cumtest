import random
import sys
import copy
from collections import deque
import re

import math
import random
import sys
import copy
from collections import deque


mod = 100000
a = [[] for i in range(mod)]
f1, f2 = 1, 1
a[1].append(1)
while f2 < 10 ** 5001:
    f1, f2 = f2, f1 + f2
    a[f2 % mod].append(f2)
n = int(input())
for i in range(n):
    x = int(input())
    if x in a[x % mod]:
        print("Yes")
    else:
        print("No")