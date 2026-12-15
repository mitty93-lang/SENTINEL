# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def solve(data):
    if type(data) is not list or len(data) != 3:
        raise ValueError()
    labels, threshold, snapshots = data
    if type(labels) is not list or type(snapshots) is not list:
        raise ValueError()
    if any(type(label) is not str or not label.strip() for label in labels):
        raise ValueError()
    roster = set(labels)
    if len(roster) != len(labels) or type(threshold) is not int or not 1 <= threshold <= len(roster):
        raise ValueError()
    report = []
    for row in snapshots:
        if type(row) is not dict or not roster.issuperset(row):
            raise ValueError()
        if any(type(value) is not bool for value in row.values()):
            raise ValueError()
        lower = sum(row.values())
        upper = lower + len(roster) - len(row)
        verdict = "uncertain"
        if lower >= threshold:
            verdict = "met"
        elif upper < threshold:
            verdict = "missed"
        report.append([lower, upper, verdict])
    return report


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
