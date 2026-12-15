# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json
import sys


def solve(history):
    if type(history) is not list:
        raise ValueError()
    observations = {}
    for index, snapshot in enumerate(history):
        if type(snapshot) is not dict:
            raise ValueError()
        for label, state in snapshot.items():
            if not label.strip() or type(state) is not bool:
                raise ValueError()
            observations.setdefault(label, []).append(index)
    result = {}
    for label, indices in sorted(observations.items()):
        start = 0
        gaps = []
        for end in indices + [len(history)]:
            if start < end:
                gaps.append([start, end])
            start = end + 1
        result[label] = gaps
    return result


if __name__ == "__main__":
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY", file=sys.stderr)
    try:
        print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError, TypeError, RecursionError):
        sys.exit(2)
