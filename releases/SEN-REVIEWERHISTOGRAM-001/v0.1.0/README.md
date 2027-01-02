# ReviewerHistogram v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Report an anonymous histogram of backup staffing needs under simultaneous outages in offline evidence review.

Use up to 500 source and reviewer pairs in rows. Use printable ASCII pseudonyms of length 1–100 without outer whitespace. Each of 1–64 states is a pair containing a positive integer percentage weight and a mapping of every reviewer (at most eight) to an integer availability percentage from 0 to 100. Weights must sum to 100. Set target from zero to the number of distinct represented sources and confidence to an integer percentage from 1 to 100. Enumerate independent availability within each scenario and compute maximum one-to-one assignments. Each backup is always available and can review any single remaining source. Compute the requested quantile of the shortfall in the weighted distribution, then set availability to zero for every member of a fixed outage group across all states. Set lost to an integer from zero through the reviewer count. Report counts as [backup requirement, number of outage groups] and the exact mean across equally weighted groups. Normal is the baseline requirement before forced outages. This is a scenario summary, not a probability model for group selection. Use only synthetic or authorized pseudonyms locally.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["a", "x"], ["b", "y"]], "states": [[100, {"x": 100, "y": 0}]], "target": 2, "confidence": 100, "lost": 1}
```

Expected output

```json
{"normal": 1, "counts": [[1, 1], [2, 1]], "mean": "3/2"}
```
