# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError()
    return result


def solve(data):
    if type(data) is not list or len(data) != 4:
        raise ValueError()
    now, age, minimum, records = data
    if any(type(v) is not int or v < 0 for v in (now, age, minimum)):
        raise ValueError()
    if minimum < 1 or type(records) is not list:
        raise ValueError()
    latest = {}
    for record in records:
        if type(record) is not list or len(record) != 3:
            raise ValueError()
        family, tick, value = record
        if type(family) is not str or not family.strip() or type(value) is not bool:
            raise ValueError()
        if type(tick) is not int or tick < 0:
            raise ValueError()
        if not now-age <= tick <= now:
            continue
        if family not in latest or latest[family][0] < tick:
            latest[family] = (tick, {value})
        elif tick == latest[family][0]:
            latest[family][1].add(value)
    votes = [0, 0]
    events = {now: [0, 0]}
    for tick, values in latest.values():
        if len(values) == 1:
            vote = next(iter(values))
            votes[vote] += 1
            events.setdefault(tick + age + 1, [0, 0])[vote] += 1
    timeline = []
    for tick in sorted(events):
        for side in (0, 1):
            votes[side] -= events[tick][side]
        negative, positive = votes
        if positive >= minimum:
            status = "split" if negative >= minimum else "corroborated"
        else:
            status = "contradicted" if negative >= minimum else "insufficient"
        if not timeline or status != timeline[-1][1]:
            timeline.append([tick, status, positive, negative])
    return timeline


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
