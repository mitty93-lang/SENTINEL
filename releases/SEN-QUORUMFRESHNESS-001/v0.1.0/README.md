# QuorumFreshness v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Evaluate offline corroboration using the most recent observation from each source family.

Supply [as-of tick, maximum age, minimum families, observations]. Each observation is [family name, tick, boolean] for one proposition. Use nonnegative integer ticks and age, a positive integer minimum and nonblank case-sensitive family names. Future observations are excluded. Age at the inclusive limit is current. Identical latest records count once. Opposite values tied at the latest tick produce a conflict. Return [status, positive, negative, conflicting, expired] with sorted family lists. Only unambiguous current families vote. Status is split when both sides meet the minimum, corroborated or contradicted when only that side does, and insufficient otherwise. Family labels and timestamps are caller supplied. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[5, 2, 1, [["a", 3, true], ["b", 2, false], ["a", 1, false], ["c", 6, false]]]`

Expected JSON output is `["corroborated", ["a"], [], [], ["b"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
