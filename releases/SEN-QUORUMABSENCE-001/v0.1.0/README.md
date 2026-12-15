# QuorumAbsence v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Distinguish missing observations from explicit negative evidence in offline readiness histories.

Supply a list of snapshots mapping evidence labels to true or false. Returns every missing interval per observed label, including leading and trailing gaps. Each pair is a zero-based start and exclusive end. An explicit false is present. Labels never observed cannot be inferred. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[{}, {"a": false}, {}, {"b": true}]`

Expected JSON output is `{"a": [[0, 1], [2, 4]], "b": [[0, 3]]}`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
