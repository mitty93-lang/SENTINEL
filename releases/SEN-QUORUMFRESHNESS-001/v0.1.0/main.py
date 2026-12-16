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
        if tick > now:
            continue
        if family not in latest or latest[family][0] < tick:
            latest[family] = (tick, {value})
        elif tick == latest[family][0]:
            latest[family][1].add(value)
    positive, negative, conflict, expired = [], [], [], []
    for family in sorted(latest):
        tick, values = latest[family]
        if now - tick > age:
            expired.append(family)
        elif len(values) > 1:
            conflict.append(family)
        elif True in values:
            positive.append(family)
        else:
            negative.append(family)
    if len(positive) >= minimum:
        status = "split" if len(negative) >= minimum else "corroborated"
    else:
        status = "contradicted" if len(negative) >= minimum else "insufficient"
    return [status, positive, negative, conflict, expired]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
