# SENTINEL Local Assessment Findings v0.1.0

SEN-AUDIT-001: Convert authorized assessment observations into repeatable control findings. Supply a JSON list of rules and a JSON object of scalar observations. The report separates failed comparisons, missing evidence, type mismatches, and passes. It contains control and evidence IDs, not the actual or expected evidence values.

```
python tool.py rules.json observations.json
python -m unittest -v
```

Python 3.10+, standard library. Each rule has an `id`, an `evidence` key, an `op` (`eq`, `min`, or `max`), and an `expected` value. Threshold operators are numeric and inclusive. Equality does not coerce types. Use non-sensitive IDs. Exit 0 means every rule passed; exit 1 means one or more rules did not pass; exit 2 rejects invalid input. The tool reads local files only and does not establish that observations are authentic or complete.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
