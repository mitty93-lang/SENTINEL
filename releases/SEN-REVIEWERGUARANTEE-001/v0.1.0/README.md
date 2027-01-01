# ReviewerGuarantee v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

[NULLIFY Attribution License 1.0](LICENSE) · LicenseRef-NULLIFY-Attribution-1.0

Compare pooled coverage confidence with a requirement that every availability scenario meet the same threshold.

Use up to 500 source and reviewer pairs in rows. Use printable ASCII pseudonyms of length 1–100 without outer whitespace. Each of 1–64 states is a pair containing a positive integer percentage weight and a mapping of every reviewer (at most eight) to an integer availability percentage from 0 to 100. Weights must sum to 100. Set target from zero to the number of distinct represented sources and confidence to an integer percentage from 1 to 100. Enumerate independent availability within each scenario and compute maximum one-to-one assignments. Each backup reviewer is always available and can review any one remaining source. Pooled counts backups for the weighted distribution. By_state gives each conditional requirement in input order. Guaranteed is their maximum, which meets the requested probability in every modeled state. Synthetic offline planning only. See https://docs.python.org/3/library/fractions.html for rational arithmetic.

Run python main.py with one UTF-8 JSON document on standard input, up to 8 MiB. Duplicate keys or invalid input return status 2. Use Python 3.12 with its standard library. Run python test.py for fixtures and python package.py rebuilt.zip for reproduction.

Example input

```json
{"rows": [["A", "1"], ["B", "2"]], "states": [[90, {"1": 100, "2": 100}], [10, {"1": 0, "2": 0}]], "target": 2, "confidence": 90}
```

Expected output

```json
{"pooled": 0, "guaranteed": 2, "by_state": [0, 2]}
```
