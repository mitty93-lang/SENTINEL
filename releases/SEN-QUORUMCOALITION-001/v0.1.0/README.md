# QuorumCoalition v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Find the best joint change to at most two source families in an offline evidence timeline.

Input [start, exclusive stop, maximum age, minimum families, records]. Times and ages are nonnegative integers, start precedes stop and minimum is a positive integer. Each record is [nonblank family, observation tick, receipt tick, boolean]. Receipt cannot precede observation. Votes count from receipt through observation plus age inclusive. Only each family's latest eligible observation votes and ties with conflicting values abstain. Positive and negative votes reaching the threshold imply corroborated and contradicted respectively, both imply split and neither insufficient.

Compare each verdict to the timeline with all receipts at observation. Try making zero, one or two entire families immediate. Return [original differing ticks, least differing ticks, chosen family names]. Ties prefer fewer changes then lexicographically earlier names. Pair effects need not equal summed individual effects, so all pairs of delayed families are eligible. Runtime O((1+families squared) n log(n+1)). This is timing sensitivity analysis on caller-supplied evidence. No data is altered. Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 4, 1, 2, [["b", 1, 3, true], ["a", 1, 3, true]]]`

Expected JSON output is `[2, 0, ["a", "b"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
