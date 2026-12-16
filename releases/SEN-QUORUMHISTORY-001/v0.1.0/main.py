# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError()
    return result


def solve(data):
    if type(data) is not list or len(data) != 5:
        raise ValueError()
    start, stop, age, minimum, records = data
    if any(type(v) is not int or v < 0 for v in (start, stop, age, minimum)):
        raise ValueError()
    if start >= stop or minimum < 1 or type(records) is not list:
        raise ValueError()
    observations = {}
    for record in records:
        if type(record) is not list or len(record) != 3:
            raise ValueError()
        family, tick, value = record
        if type(family) is not str or not family.strip() or type(value) is not bool:
            raise ValueError()
        if type(tick) is not int or tick < 0:
            raise ValueError()
        if start-age <= tick < stop:
            observations.setdefault(family, {}).setdefault(tick, set()).add(value)
    events = {start: [0, 0], stop: [0, 0]}
    for history in observations.values():
        ticks = sorted(history) + [stop]
        for tick, following in zip(ticks, ticks[1:]):
            if len(history[tick]) != 1:
                continue
            side = next(iter(history[tick]))
            left, right = max(start, tick), min(following, tick+age+1)
            if left < right:
                events.setdefault(left, [0, 0])[side] += 1
                events.setdefault(right, [0, 0])[side] -= 1
    runs = []
    negative = positive = 0
    ticks = sorted(events)
    for tick, following in zip(ticks, ticks[1:]):
        negative += events[tick][0]
        positive += events[tick][1]
        if positive >= minimum:
            status = "split" if negative >= minimum else "corroborated"
        else:
            status = "contradicted" if negative >= minimum else "insufficient"
        if runs and runs[-1][2] == status:
            runs[-1][1] = following
        else:
            runs.append([tick, following, status])
    return runs


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
