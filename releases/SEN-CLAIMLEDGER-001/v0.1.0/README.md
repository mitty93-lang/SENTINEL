# ClaimLedger 0.1.0

**Check that model-card numbers come from the evaluation they cite.** ClaimLedger compares structured binary classification claims with saved evaluation counts. It refuses to match claims taken from a different model digest, split or cohort, and flags incorrect sample sizes, mismatched metrics and undefined rates.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-15-04, AI security assurance.

```sh
python tool.py claims.json example.json > claims-review.json
```

Use Python 3.10+ and the two JSON examples. Each evaluation records a model SHA-256, cohort alias, split, receipt ID and four counts (true positive, true negative, false positive, false negative). Each claim names the identical model/cohort/split, one of accuracy, precision, recall or F1, its sample size and its value in parts per million: 800,000 means 80%. The tool uses exact fractions and rounds to the nearest part per million, half up. Division by zero yields an undefined finding. Use consistent positive-class definitions and pseudonymous cohort IDs.

Exit 0 matches supplied evidence, 1 emits findings, and 2 rejects malformed input. The tool does not independently validate weights, held-out data selection, fairness, robustness, predictions or receipt authenticity. It checks reporting evidence without loading a model, reading prediction data or contacting a service. Limits: 20,000 rows per file, 8 MiB input each.
