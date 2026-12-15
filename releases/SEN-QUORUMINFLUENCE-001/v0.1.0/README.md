# QuorumInfluence v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Identify which single report withdrawals change an offline evidence quorum verdict.

Supply [roster, threshold, reports]. Use distinct nonblank roster labels and a positive integer threshold up to roster size. Each report maps some labels to booleans. A label with only positive observations contributes to both support bounds. Negative-only contributes to neither. Disputed and missing labels contribute only to the upper bound. Return [baseline verdict, changes] where each change is [zero-based report index, verdict after omission]. The lower bound must reach the threshold for met. An upper bound below it means missed. Other cases are uncertain. Report trust is outside the calculation. Duplicate JSON fields are rejected. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[["a"], 1, [{"a": true}, {"a": false}]]`

Expected JSON output is `["uncertain", [[0, "missed"], [1, "met"]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
