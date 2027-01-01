# ReviewerReserve v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Estimate the minimum number of guaranteed backup reviewers for an offline evidence coverage target.

Use up to 500 source and reviewer pairs in rows. Use printable ASCII pseudonyms of length 1–100 without outer whitespace. Each of 1–64 states is a pair containing a positive integer percentage weight and a mapping of every reviewer (at most eight) to an integer availability percentage from 0 to 100. Weights must sum to 100. Set target from zero to the number of distinct represented sources and confidence to an integer percentage from 1 to 100. Within each scenario assume independent availability. Enumerate available subsets and compute maximum one-to-one assignments. Each additional reviewer is guaranteed available, can review any single remaining source and is distinct from all others. Thus each adds one to coverage until saturation. Before and after give the exact modeled probabilities of meeting the target without and with the minimum reserve. Synthetic planning only. See https://docs.python.org/3/library/fractions.html for rational arithmetic.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["A", "1"], ["B", "2"]], "states": [[100, {"1": 100, "2": 50}]], "target": 2, "confidence": 90}
```

Expected output

```json
{"reserve": 1, "before": "1/2", "after": "1"}
```
