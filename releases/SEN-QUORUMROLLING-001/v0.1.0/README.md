# QuorumRolling v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Reconstruct offline evidence verdicts as reports arrive late and age out.

Input [start, exclusive stop, maximum age, minimum families, records]. Use integer ticks 0 <= start < stop, nonnegative age and positive minimum. Records are [nonblank family string, observed tick, receipt tick, boolean], with 0 <= observed <= receipt. A report counts from receipt through observed plus age inclusive. Within each family only the latest eligible observation votes. Tied contradictions abstain. When positive and negative family counts both reach minimum the verdict is split. Positive alone means corroborated, negative alone contradicted, neither insufficient. Output [tick, verdict] rows at start and changes only. Receipt and expiry at one tick are atomic. Older observations expire no later than replacements, so a discarded observation never needs restoring. Sorting the event stream takes O(n log n) time independent of the duration. Identities and times are supplied by the caller. Reference https://docs.python.org/3/library/itertools.html#itertools.groupby

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[0, 7, 2, 1, [["a", 1, 2, true], ["b", 3, 4, false]]]`

Expected JSON output is `[[0, "insufficient"], [2, "corroborated"], [4, "contradicted"], [6, "insufficient"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
