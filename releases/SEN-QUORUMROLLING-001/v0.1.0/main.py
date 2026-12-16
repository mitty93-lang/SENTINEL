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
    cutoff, stop, age, minimum, records = data
    if any(type(v) is not int or v < 0 for v in (cutoff, stop, age, minimum)):
        raise ValueError()
    if stop <= cutoff or minimum < 1 or type(records) is not list:
        raise ValueError()
    from itertools import groupby
    arrivals = []
    for record in records:
        if type(record) is not list or len(record) != 4:
            raise ValueError()
        family, observed, received, value = record
        if type(family) is not str or not family.strip() or type(value) is not bool:
            raise ValueError()
        if type(observed) is not int or type(received) is not int or not 0 <= observed <= received:
            raise ValueError()
        end = observed + age + 1
        start = max(cutoff, received)
        if start < min(stop, end):
            arrivals.append((start, family, observed, value))
            if end < stop:
                arrivals.append((end, family, observed, None))
    latest = {}
    counts = [0, 0]

    def status():
        return ["insufficient", "contradicted", "corroborated", "split"][
            (counts[0] >= minimum) + 2 * (counts[1] >= minimum)]

    history = [[cutoff, status()]]
    for tick, group in groupby(sorted(arrivals, key=lambda row: row[0]), key=lambda row: row[0]):
        for _, family, observed, value in group:
            last, votes = latest.get(family, (-1, set()))
            if observed < last:
                continue
            if len(votes) == 1:
                counts[next(iter(votes))] -= 1
            if value is None:
                latest.pop(family, None)
                continue
            votes = votes | {value} if observed == last else {value}
            latest[family] = observed, votes
            if len(votes) == 1:
                counts[next(iter(votes))] += 1
        current = status()
        if tick == cutoff:
            history[0][1] = current
        elif current != history[-1][1]:
            history.append([tick, current])
    return history


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
