# QuorumArrival v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Reconstruct every verdict change as delayed offline evidence arrives for a fixed observation window.

Input [cutoff, age, minimum, records]. Each record is [family string, observed, received, boolean]. Integer times and age are nonnegative, receipt follows or equals observation, and minimum is a positive integer. Keep observations from cutoff minus age through cutoff inclusive. Group arrivals up to cutoff together, then process each later receipt tick atomically. Each family casts its latest observed vote. Conflicting ties abstain. Positive and negative counts independently meeting minimum mean corroborated and contradicted respectively, both mean split, neither means insufficient. Return [tick, verdict] rows at cutoff and each change. This reveals temporary reversals even when the final verdict equals the original one. Caller supplies identities and timestamps. No authenticity inference. Sorting costs O(n log n). Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[2, 2, 1, [["a", 0, 1, true], ["a", 1, 3, false], ["a", 2, 5, true]]]`

Expected JSON output is `[[2, "corroborated"], [3, "contradicted"], [5, "corroborated"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
