# QuorumSplit v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Reconcile conflicting offline evidence reports and bound quorum support across independent sources.

Supply [roster, threshold, reports]. Each report maps a subset of the unique nonblank roster labels to booleans. A label with both values is disputed. A label absent everywhere is missing. Repeated observations count once. Output lists disputed and missing labels in roster order, lower and upper possible support and verdict. Unanimous observations are fixed, while disputed and missing labels can take either value. The tool cannot establish source independence. Repeated JSON fields are rejected. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[["a", "b", "c"], 2, [{"a": true, "b": true}, {"a": false}]]`

Expected JSON output is `[["a"], ["c"], 1, 3, "uncertain"]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
