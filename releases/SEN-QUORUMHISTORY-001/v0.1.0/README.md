# QuorumHistory v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Reconstruct historical corroboration intervals from timestamped offline observations.

Supply [start, stop, maximum age, minimum families, records] with integer ticks 0 <= start < stop, nonnegative age and positive minimum. Each record is [nonblank family, nonnegative tick, boolean]. The latest observation per family is current through its timestamp plus age inclusive. Equal-time contradictions abstain. New records supersede previous ones. Output contains maximal [start, exclusive stop, status] runs. Both sides reaching threshold means split. Only positive means corroborated, only negative means contradicted, otherwise insufficient. The event sweep includes observations before start and processes simultaneous changes together. Family labels and times are supplied by the caller. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[1, 6, 2, 1, [["a", 0, true], ["b", 2, false]]]`

Expected JSON output is `[[1, 2, "corroborated"], [2, 3, "split"], [3, 5, "contradicted"], [5, 6, "insufficient"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
