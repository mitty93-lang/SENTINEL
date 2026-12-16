# QuorumLag v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Measure exactly when reporting delays change a rolling offline evidence verdict.

Input [start, exclusive stop, maximum age, minimum families, records]. Ticks 0 <= start < stop and age are nonnegative integers. Minimum is a positive integer. Records are [nonblank family, observed, received, boolean] with 0 <= observed <= received. Evidence expires after observed plus age inclusive. Only the latest eligible observation per family counts, tied disagreements abstain. Positive and negative votes reaching the minimum give corroborated and contradicted respectively, both give split, neither insufficient.

Compare actual receipt against the hypothetical same records delivered immediately at observation. Return [total differing ticks, [start, exclusive end, actual, hypothetical] rows]. Both timelines are swept by event, independent of the magnitude of the reporting horizon. Simultaneous arrivals and expirations are atomic. This measures sensitivity to supplied timestamps and makes no assertion about ground truth. Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[0, 6, 2, 1, [["x", 1, 3, true]]]`

Expected JSON output is `[2, [[1, 3, "insufficient", "corroborated"]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
