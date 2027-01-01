# ReviewerPairs v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Identify pairs of individually replaceable reviewers whose simultaneous absence reduces independent offline evidence coverage.

Supply up to 1000 [source, reviewer] records with up to 64 reviewers and 500 sources. Use pseudonymous case-sensitive printable ASCII labels of 1 to 100 characters without outer spaces. Duplicate edges count once. maximum counts disjoint source and reviewer matches. single_losses lists critical individuals. joint_only excludes any pair containing such a reviewer. Removing a replaceable reviewer leaves the maximum unchanged. A second replaceable reviewer is jointly essential precisely when it becomes critical in that reduced graph. This release incorporates the matching algorithm from ReviewerLoss. Independence here concerns labels only.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
[["A", "r"], ["A", "s"], ["B", "t"]]
```

Expected output

```json
{"maximum": 2, "single_losses": ["t"], "joint_only": [["r", "s"]]}
```
