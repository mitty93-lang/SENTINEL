# ReviewerMixture v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Model shared availability events in offline evidence review using exact scenario probabilities.

Use up to 500 source and reviewer pairs in rows. Use printable ASCII pseudonyms of length 1–100 without outer whitespace. Each of 1–64 states is a pair containing a positive integer percentage weight and a mapping of every reviewer (at most eight) to an integer availability percentage from 0 to 100. Weights must sum to 100. Within each scenario assume independence. Enumerate every available subset and maximize one-to-one assignments by augmenting paths. Mix those distributions by weight. Results describe assumptions only. Distribution entries give covered count and exact probability. Mean is expected coverage. A common outage can change both even when marginal probabilities are fixed. See https://docs.python.org/3/library/fractions.html for rational arithmetic.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["A", "1"], ["A", "2"]], "states": [[50, {"1": 100, "2": 100}], [50, {"1": 0, "2": 0}]]}
```

Expected output

```json
{"distribution": [[0, "1/2"], [1, "1/2"]], "mean": "1/2"}
```
