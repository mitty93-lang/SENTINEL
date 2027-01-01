# ReviewerRisk v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Compute an exact evidence coverage distribution from independent reviewer availability assumptions.

Supply rows of [source, reviewer] pairs and a present map of integer availability percentages (0 to 100) for exactly the reviewers listed. Use up to 500 offline records, 14 reviewers and 500 sources with synthetic printable ASCII labels of 1 to 100 characters without outer spaces. Duplicate edges count once. Each subset has weight equal to the product of presence or absence percentages divided by 100 to the reviewer count. Enumerate nonzero subsets and find the largest matching with distinct sources and reviewers, as in ReviewerAbsence. Return [coverage, probability] rows and mean coverage as exact rational strings. This is a hypothetical model. It neither estimates staff reliability nor handles correlated absences.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["A", "r"], ["A", "s"], ["B", "t"]], "present": {"r": 50, "s": 50, "t": 100}}
```

Expected output

```json
{"distribution": [[1, "1/4"], [2, "3/4"]], "mean": "7/4"}
```
