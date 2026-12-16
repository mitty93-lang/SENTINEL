# QuorumGrace v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Minimize total disagreement time beyond a grace period that resets after each return to agreement.

Input [start, exclusive stop, nonempty age limits, minimum families, latency cap, budget, grace, records]. Use nonnegative integer ticks and ages with start before stop and a positive integer threshold. Each record is [nonblank family, observation tick, receipt tick, boolean]. Receipt cannot precede observation. Each family votes using the latest eligible observation from receipt through observation plus age inclusive. Equal-time contradictions abstain. Positive and negative counts reaching minimum mean corroborated and contradicted respectively, both split and neither insufficient.

Budget is a nonnegative integer. Charge one unit per tick removed from each receipt across all supplied records, including repeats and rows outside the evaluation interval. Only affordable choices qualify. Grace is a nonnegative integer. For each age sum max(0, length minus grace) over runs of differing verdicts inside the observation window. Adjacent disagreements belong to the same run even when labels change. Compare verdicts against the hypothetical all-immediate timeline. Choose up to two families whose receipts arrive no later than observation plus the nonnegative integer cap, keeping earlier receipts unchanged, minimizing the worst excess time across ages, then the sum, then ticks spent, then change count and finally sorted names. Evaluate each choice once and keep the best choice per exact spend. Scan spends in increasing order, retaining only strict improvements in the pair (worst excess, sum of excess times). The last retained row affordable at a smaller budget solves that budget too. Output a list beginning at zero, each row [ticks spent, chosen families, rows of [age, original excess time, revised excess time]] with distinct ages sorted ascending. This offline sensitivity analysis assumes supplied timestamps and cannot establish the truth of reports. Complexity O(ages (1+families squared) n log(n+1)). Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[0, 6, [0], 1, 0, 2, 1, [["x", 0, 1, true], ["x", 1, 2, false], ["y", 4, 5, true]]]`

Expected JSON output is `[[0, [], [[0, 1, 1]]], [2, ["x"], [[0, 1, 0]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
