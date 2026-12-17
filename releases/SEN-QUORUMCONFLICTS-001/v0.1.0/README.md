# QuorumConflicts v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Compare offline receipt improvements when two evidence families cannot be changed together.

Input [start, exclusive stop, nonempty age limits, minimum families, budget, grace, tariffs, conflicts, records]. Use nonnegative integer ticks and ages with start before stop and a positive integer threshold. Each record is [nonblank family, observation tick, receipt tick, boolean]. Receipt cannot precede observation. Each family votes using the latest eligible observation from receipt through observation plus age inclusive. Equal-time contradictions abstain. Positive and negative counts reaching minimum mean corroborated and contradicted respectively, both split and neither insufficient.

Budget is a nonnegative integer. Tariffs is a JSON object mapping every recorded family and no others to [nonnegative integer setup cost, positive integer rate, nonnegative integer target delay]. Use null in place of a tariff for each fixed family. Its votes and delays remain in both the baseline and the evaluation of every option. Only priced families can be selected. Charge each changed family its setup once plus its rate per tick removed from each receipt across all supplied records, including repeats and rows outside the evaluation interval. Only affordable choices qualify. Grace is a nonnegative integer. For each age sum the squares of max(0, length minus grace) over runs of differing verdicts inside the observation window. Adjacent disagreements belong to the same run even when labels change. Compare verdicts against the hypothetical all-immediate timeline. Conflicts is a list of unordered pairs of distinct recorded family names. Duplicate pairs are harmless. Each listed pair is forbidden as a joint change. Either eligible member can still be selected alone. Choose up to two families whose receipts arrive no later than observation plus their own target delay, keeping earlier receipts unchanged, minimizing the worst score across ages, then the sum, then units spent, then change count and finally sorted names. Evaluate each choice once and keep the best choice per exact spend. Scan spends in increasing order, retaining only strict improvements in the pair (worst score, sum of scores). The last retained row affordable at a smaller budget solves that budget too. Output a list beginning at zero, each row [units spent, chosen families, rows of [age, original score, revised score]] with distinct ages sorted ascending. This offline sensitivity analysis assumes supplied timestamps and cannot establish the truth of reports. Complexity O(ages (1+families squared) n log(n+1)). Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 5, [2], 2, 6, 1, {"x": [0, 1, 0], "y": [0, 1, 0]}, [["y", "x"]], [["x", 1, 4, true], ["y", 1, 4, true]]]`

Expected JSON output is `[[0, [], [[2, 4, 4]]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
