# ReviewerAbsence v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Report the exact distribution of remaining evidence coverage for a fixed number of missing reviewers.

Input rows are up to 500 offline [source, reviewer] records with up to 16 distinct reviewers. Use synthetic printable ASCII labels up to 100 characters without outer spaces. Duplicate records count once. absent is a nonnegative integer up to the reviewer count. Enumerate every subset of that size and find a maximum disjoint matching of remaining sources and reviewers by augmenting paths as in ReviewerPairs. histogram lists [matching size, subset count] in ascending order. worst_example is the lexicographically first minimizing subset. Frequencies describe equal weighting of subsets and do not predict actual absences or evidence quality.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["A", "r"], ["A", "s"], ["B", "t"]], "absent": 1}
```

Expected output

```json
{"histogram": [[1, 1], [2, 2]], "worst_example": ["t"]}
```
