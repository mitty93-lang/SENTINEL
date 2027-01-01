# ReviewerCoalition v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Find every simultaneous reviewer outage of a given size that maximizes backup demand for offline evidence coverage.

Use up to 500 source and reviewer pairs in rows. Use printable ASCII pseudonyms of length 1–100 without outer whitespace. Each of 1–64 states is a pair containing a positive integer percentage weight and a mapping of every reviewer (at most eight) to an integer availability percentage from 0 to 100. Weights must sum to 100. Set target from zero to the number of distinct represented sources and confidence to an integer percentage from 1 to 100. Enumerate independent availability within each scenario and compute maximum one-to-one assignments. Each backup is always available and can review any single remaining source. Compute the requested quantile of the shortfall in the weighted distribution, then set availability to zero for every member of a fixed outage group across all states. Set lost to an integer from zero through the reviewer count. Enumerate every group of exactly that size and return all groups tied for greatest backup demand. Use authorized pseudonymous or synthetic data locally.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["a", "x"], ["b", "y"]], "states": [[100, {"x": 100, "y": 100}]], "target": 2, "confidence": 100, "lost": 2}
```

Expected output

```json
{"normal": 0, "worst": 2, "groups": [["x", "y"]]}
```
