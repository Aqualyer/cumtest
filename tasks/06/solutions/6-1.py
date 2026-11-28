T = int(input())
arr = list(map(int, input().split()))
price = dict()
for i in range(31):
    price[arr[i]] = min(price.get(arr[i], 1e18), 2 ** i)
pairs_prices = [(tup[1] - tup[0], tup[0], tup[1]) for tup in price.items()]
pairs_prices.sort()
ans = 1e18
pre_ans = 0
#
tek_time = 1
tek_cost = 1e18
for aha, time, cost in pairs_prices:
    if cost * (T // time + (T % time != 0)) < tek_cost * (T // tek_time + (T % tek_time != 0)):
        tek_time = time
        tek_cost = cost
ans = tek_cost * (T // tek_time + (T % tek_time != 0))
#
for haha in range(31):
    tek_time = 1
    tek_cost = 1e18
    for ahah, time, cost in pairs_prices[haha:]:
        if (cost * (T // time) if T >= time else 1e18) < (tek_cost * (T // tek_time) if T >= tek_time else 1e18):
            tek_time = time
            tek_cost = cost
    #
    if tek_cost == 1e18:
        for aha, time, cost in pairs_prices:
            if cost * (T // time + (T % time != 0)) < tek_cost * (T // tek_time + (T % tek_time != 0)):
                tek_time = time
                tek_cost = cost
        pre_ans += tek_cost * (T // tek_time + (T % tek_time != 0))
        ans = min(pre_ans, ans)
        break
    #
    pre_ans += tek_cost * (T // tek_time)
    T %= tek_time
    #
    for aha, time, cost in pairs_prices:
        if cost * (T // time + (T % time != 0)) < tek_cost * (T // tek_time + (T % tek_time != 0)):
            tek_time = time
            tek_cost = cost
    pre_ans += tek_cost * (T // tek_time + (T % tek_time != 0))
    #
    ans = min(pre_ans, ans)
    pre_ans -= tek_cost * (T // tek_time + (T % tek_time != 0))
#
print(int(ans))