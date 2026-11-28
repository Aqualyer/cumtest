n = int(input())

time_events = []

for _ in range(n):
    start_hour, start_minute, end_hour, end_minute = map(int, input().split())

    start_time = start_hour * 60 + start_minute
    end_time = end_hour * 60 + end_minute

    if end_time > start_time:
        time_events.append((start_time, 1))
        time_events.append((end_time, -1))
    else:
        time_events.append((start_time, 1))
        time_events.append((1440, -1))
        time_events.append((0, 1))
        time_events.append((end_time, -1))

for minute in range(1440):
    time_events.append((minute, 2))

time_events.sort()

result = 0
current_open = 0

for time, event_type in time_events:
    if event_type == 2:
        if current_open == n:
            result += 1
    else:
        current_open += event_type

print(result)