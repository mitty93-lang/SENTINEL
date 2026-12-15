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
    roster, threshold, reports = data
    if type(roster) is not list or type(reports) is not list:
        raise ValueError()
    if any(type(name) is not str or not name.strip() for name in roster):
        raise ValueError()
    if type(threshold) is not int or not 1 <= threshold <= len(roster):
        raise ValueError()
    evidence = {name: set() for name in roster}
    if len(evidence) != len(roster):
        raise ValueError()
    for report in reports:
        if type(report) is not dict:
            raise ValueError()
        for name, value in report.items():
            if name not in evidence or type(value) is not bool:
                raise ValueError()
            evidence[name].add(value)
    disputed = [name for name in roster if len(evidence[name]) == 2]
    missing = [name for name in roster if not evidence[name]]
    lower = sum(values == {True} for values in evidence.values())
    upper = lower + len(disputed) + len(missing)
    verdict = "uncertain"
    if lower >= threshold:
        verdict = "met"
    elif upper < threshold:
        verdict = "missed"
    return [disputed, missing, lower, upper, verdict]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
