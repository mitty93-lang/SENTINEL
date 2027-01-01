# WitnessCover v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Certify the largest offline evidence sample with distinct sources and reviewers using a minimum vertex cover.

Input is a list of [source, reviewer] label pairs, at most 10000 records and 500 sources. Use synthetic or pseudonymous printable ASCII labels of 1 to 100 characters without outer spaces. Labels are case sensitive. Repeated edges count once. Augmenting paths increase the matching until no further improvement is possible. Starting at unmatched sources, follow incident edges and matched reviewers back to sources. Unreached sources and reached reviewers cover every edge with exactly one endpoint per matched pair. The cover bounds any matching from above. This checks label separation only and cannot establish actual independence or authenticity.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
[["A", "1"], ["A", "2"], ["B", "1"]]
```

Expected output

```json
{"pairs": [["A", "2"], ["B", "1"]], "cover_sources": ["A", "B"], "cover_reviewers": []}
```
