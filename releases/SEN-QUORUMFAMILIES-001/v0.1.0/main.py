# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError()
    return result


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    roster, minimum, reports = data
    if type(roster) is not list or not roster or type(reports) is not list:
        raise ValueError()
    if any(type(name) is not str or not name.strip() for name in roster):
        raise ValueError()
    if type(minimum) is not int or minimum < 1:
        raise ValueError()
    evidence = {name: {} for name in roster}
    if len(evidence) != len(roster):
        raise ValueError()
    for report in reports:
        if type(report) is not list or len(report) != 2:
            raise ValueError()
        family, observations = report
        if type(family) is not str or not family.strip() or type(observations) is not dict:
            raise ValueError()
        for name, value in observations.items():
            if name not in evidence or type(value) is not bool:
                raise ValueError()
            evidence[name].setdefault(family, set()).add(value)
    result = {}
    for name, families in evidence.items():
        positive = sum(v == {True} for v in families.values())
        negative = sum(v == {False} for v in families.values())
        conflicts = len(families) - positive - negative
        if positive >= minimum:
            status = "split" if negative >= minimum else "corroborated"
        else:
            status = "contradicted" if negative >= minimum else "insufficient"
        result[name] = [positive, negative, conflicts, status]
    return result


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
