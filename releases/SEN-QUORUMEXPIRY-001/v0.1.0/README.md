# QuorumExpiry v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Forecast when an offline evidence verdict will change as source observations expire.

Supply [as-of tick, maximum age, minimum families, observations]. Each observation is [nonblank family name, tick, boolean]. Use integer ticks and age at least zero and a positive integer minimum. Only the latest observation per case-sensitive family at or before the as-of tick counts. Tied conflicts abstain. A vote expires one tick after reaching maximum age. Return [tick, status, positive count, negative count] at the initial tick and each subsequent status change assuming no new observations. Simultaneous expiries are applied together. Both sides reaching minimum yields split. One side yields corroborated or contradicted. Otherwise support is insufficient. Timestamps and family identities are supplied by the caller. JSON reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, 2, 1, [["a", 1, true], ["b", 3, false], ["c", 4, true]]]`

Expected JSON output is `[[3, "split", 1, 1], [4, "contradicted", 0, 1], [6, "insufficient", 0, 0]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
