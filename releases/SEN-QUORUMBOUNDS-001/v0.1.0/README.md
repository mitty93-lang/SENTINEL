# QuorumBounds v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Classify offline evidence snapshots by whether missing observations can change a quorum decision.

Input is [expected labels, threshold, snapshots]. Use distinct nonblank strings, a positive integer threshold up to roster size, and a list of mappings from roster names to booleans. For each snapshot return [confirmed count, possible count, verdict]. A missing label could be either true or false. A quorum is met if the lower bound reaches threshold, missed if even the upper bound falls short, and uncertain otherwise. This is a summary of supplied evidence only. JSON reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[["a", "b"], 2, [{"a": true}, {"a": false}, {"a": true, "b": true}]]`

Expected JSON output is `[[1, 2, "uncertain"], [0, 1, "missed"], [2, 2, "met"]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
