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
    cutoff, age, minimum, records = data
    if any(type(v) is not int or v < 0 for v in (cutoff, age, minimum)):
        raise ValueError()
    if minimum < 1 or type(records) is not list:
        raise ValueError()
    available, complete = {}, {}
    for record in records:
        if type(record) is not list or len(record) != 4:
            raise ValueError()
        family, observed, received, value = record
        if type(family) is not str or not family.strip() or type(value) is not bool:
            raise ValueError()
        if type(observed) is not int or type(received) is not int or not 0 <= observed <= received:
            raise ValueError()
        if not cutoff-age <= observed <= cutoff:
            continue
        for view in (available, complete) if received <= cutoff else (complete,):
            if family not in view or observed > view[family][0]:
                view[family] = (observed, {value})
            elif observed == view[family][0]:
                view[family][1].add(value)

    def vote(view, family):
        if family not in view:
            return "absent"
        values = view[family][1]
        if len(values) == 2:
            return "conflict"
        return "positive" if True in values else "negative"

    def verdict(view):
        votes = [vote(view, family) for family in view]
        if votes.count("positive") >= minimum:
            return "split" if votes.count("negative") >= minimum else "corroborated"
        return "contradicted" if votes.count("negative") >= minimum else "insufficient"

    changes = []
    for family in sorted(complete):
        before, after = vote(available, family), vote(complete, family)
        if before != after:
            changes.append([family, before, after])
    return [verdict(available), verdict(complete), changes]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
