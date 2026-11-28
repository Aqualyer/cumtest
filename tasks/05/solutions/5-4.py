def perecech(n1, n2):
    x1, y1 = n1
    x2, y2 = n2
    x = max(x1, x2)
    y = min(y1, y2)
    if x > y or x == y:
        return [0, 0]
    return [x, y]


n = int(input())
intervals = []
together1 = []
together2 = []
for i in range(n):
    x1, y1, x2, y2 = map(int, input().split())
    if x1 != x2 or y1 != y2:
        start = x1 * 60 + y1
        stop = x2 * 60 + y2
        if start < stop:
            intervals.append([start, stop])
        else:
            together1.append([0, stop])
            together2.append([start, 24 * 60])
if len(intervals) + len(together1) + len(together2) == 0:
    print(24 * 60)
elif len(intervals) == 0:
    absolut1 = [together1[0]]
    absolut2 = [together2[0]]
    for i in together1:
        absolut1[0] = perecech(absolut1[0], i)
    for i in together2:
        absolut2[0] = perecech(absolut2[0], i)
    summ = 0
    for i in absolut1:
        x1, x2 = i
        summ += x2 - x1
    for i in absolut2:
        x1, x2 = i
        summ += x2 - x1
    print(summ)
else:
    intervals = sorted(intervals)
    absolut = []
    if len(together1) != 0:
        for i in together1:
            time = [i]
            for j in intervals:
                time = perecech(time[0], j)
            absolut.append(time)
    if len(together2) != 0:
        for i in together2:
            time = [i]
            for j in intervals:
                time = perecech(time[0], j)
            absolut.append(time)
    else:
        absolut = [intervals[0]]
        for i in intervals:
            absolut[0] = perecech(absolut[0], i)
    summ = 0
    for i in absolut:
        x1, x2 = i
        summ += x2 - x1
    print(summ)