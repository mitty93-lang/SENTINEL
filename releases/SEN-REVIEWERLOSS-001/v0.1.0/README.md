# ReviewerLoss v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Report which single reviewer losses reduce an offline evidence matching.

Supply up to 10000 [source, reviewer] pairs with at most 500 sources. Use pseudonymous, printable ASCII labels of length 1 to 100 without outer spaces. Labels are case sensitive. Repeated pairs count once. Start with a maximum matching as in WitnessCover. From unmatched reviewers follow alternating paths through sources to their matched reviewers. Flipping a path frees the endpoint without reducing sample size. Conversely two maximum matchings leaving different reviewers free differ by alternating paths and cycles. Every unreachable reviewer is therefore critical and losing one reduces the maximum by one. Replaceable includes unused reviewers. This is a single-loss result for supplied labels only. It does not establish actual evidence quality.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
[["A", "1"], ["A", "2"], ["B", "3"]]
```

Expected output

```json
{"maximum": 2, "critical": ["3"], "replaceable": ["1", "2"]}
```
