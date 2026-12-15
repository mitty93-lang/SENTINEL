# QuorumFamilies v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Group offline observations by source family to prevent repeated reports from inflating corroboration.

Supply [roster, minimum families, reports]. Each report is [family name, mapping of roster labels to booleans]. Use distinct nonblank roster labels, nonblank family names and a positive integer minimum. Names are case sensitive. Each family contributes once per label. If it supplies both values, record a conflict and withhold its vote. Output maps each label to [positive families, negative families, conflicting families, status]. Status is corroborated or contradicted when only that side meets the minimum, split when both do, and insufficient otherwise. Family identities are caller supplied. Duplicate JSON keys are rejected. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[["x"], 1, [["a", {"x": true}], ["a", {"x": false}], ["b", {"x": true}]]]`

Expected JSON output is `{"x": [1, 0, 1, "corroborated"]}`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
