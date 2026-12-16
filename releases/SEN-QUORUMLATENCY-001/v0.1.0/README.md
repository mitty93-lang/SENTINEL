# QuorumLatency v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Choose up to two reporting families for a specified latency cap to minimize worst-case disagreement across age limits.

Input [start, exclusive stop, nonempty age limits, minimum families, latency cap, records]. Use nonnegative integer ticks and ages with start before stop and a positive integer threshold. Each record is [nonblank family, observation tick, receipt tick, boolean]. Receipt cannot precede observation. Each family votes using the latest eligible observation from receipt through observation plus age inclusive. Equal-time contradictions abstain. Positive and negative counts reaching minimum mean corroborated and contradicted respectively, both split and neither insufficient.

For each age compare verdicts against the hypothetical all-immediate timeline. Choose up to two families whose receipts arrive no later than observation plus the nonnegative integer cap, keeping earlier receipts unchanged, minimizing the worst number of differing ticks, then the sum, then change count and finally sorted names. Output [chosen families, rows of [age, original differing ticks, revised differing ticks]] with distinct ages sorted ascending. This offline sensitivity analysis assumes supplied timestamps and cannot establish the truth of reports. Complexity O(ages (1+families squared) n log(n+1)). Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 5, [0, 2], 1, 1, [["x", 1, 4, true]]]`

Expected JSON output is `[["x"], [[0, 1, 1], [2, 3, 1]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
