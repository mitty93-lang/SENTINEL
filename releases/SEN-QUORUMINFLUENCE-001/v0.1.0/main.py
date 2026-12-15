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
    counts = {name: [0, 0] for name in roster}
    if len(counts) != len(roster):
        raise ValueError()
    for report in reports:
        if type(report) is not dict:
            raise ValueError()
        for name, value in report.items():
            if name not in counts or type(value) is not bool:
                raise ValueError()
            counts[name][value] += 1

    def verdict(yes, no):
        if yes >= threshold:
            return "met"
        if len(roster) - no < threshold:
            return "missed"
        return "uncertain"

    yes = sum(f == 0 and t > 0 for f, t in counts.values())
    no = sum(t == 0 and f > 0 for f, t in counts.values())
    baseline = verdict(yes, no)
    changes = []
    for index, report in enumerate(reports):
        positive, negative = yes, no
        for name, value in report.items():
            pair = counts[name]
            if pair[value] != 1:
                continue
            if value:
                positive -= pair[0] == 0
                negative += pair[0] > 0
            else:
                negative -= pair[1] == 0
                positive += pair[1] > 0
        after = verdict(positive, negative)
        if after != baseline:
            changes.append([index, after])
    return [baseline, changes]


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin, object_pairs_hook=unique_fields))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
