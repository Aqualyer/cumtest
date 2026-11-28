n = int(input())
ivents = []
count = 0
ans = 0
for _ in range(n):
    s_h, s_m, f_h, f_m = map(int, input().split())
    if (s_h, s_m) == (f_h, f_m):
        count += 1
    elif s_h * 60 + s_m > f_h * 60 + s_m:
        ivents.append((s_h * 60 + s_m, 1))
        ivents.append((1440, -1))
        ivents.append((0, 1))
        ivents.append((f_h * 60 + f_m, -1))
    else:
        ivents.append((s_h * 60 + s_m, 1))
        ivents.append((f_h * 60 + f_m, -1))
if len(ivents) == 0 and count == n:
    print(1440)
else:
    ivents.append((1440, 0))
    ivents.sort()
    for i in range(len(ivents)):
        if count == n:
            ans += ivents[i][0] - ivents[i - 1][0]
        count += ivents[i][1]
    print(ans)