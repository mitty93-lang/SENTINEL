# QuorumRepair v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Rank source families by the change in offline verdict disagreement if their reports arrived immediately.

Input [start, exclusive stop, maximum age, minimum families, records]. Use 0 <= start < stop, nonnegative age and a positive threshold, all integers. Each record is [nonblank family, observation tick, receipt tick, boolean] with 0 <= observation <= receipt. A report counts from receipt through observation plus age inclusive. Each family votes from its latest eligible observation. Conflicting ties abstain. A threshold on positive or negative votes gives corroborated or contradicted respectively, both give split and neither insufficient.

The comparison timeline assumes all reports arrive at observation. Output [baseline differing ticks, rows of [family, remaining differing ticks, reduction]] sorted by descending reduction then family. Each row changes one family only. Negative reductions are possible and effects need not add. No report is changed on disk and no factual accuracy is inferred. Complexity O((families+1) n log(n+1)) using event sweeps. Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[0, 6, 2, 1, [["x", 1, 3, true]]]`

Expected JSON output is `[2, [["x", 0, 2]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
