# SENTINEL Assessment Coverage and Cost Comparator v0.1.0

SEN-EQUITY-001: Compare assessment options over the same controls, using local user-supplied costs and coverage results. The JSON report lists covered, uncovered, and unassessed controls separately, totals costs, and computes exact cost per covered control.

```
python tool.py comparison.csv
python -m unittest -v
```

Python 3.10+, standard library. Use UTF-8 CSV with the headers `option,control,status,cost_minor,currency`. Give each option one row per control, with status `covered`, `not_covered`, or `not_assessed`. Enter nonnegative integer costs in minor units, using the same three-letter currency code throughout. Allocate shared costs once across control rows before import. The comparator neither validates currency codes against a registry nor converts currencies. It reports exact ratios as strings, using numerator/denominator when required and null when no controls are covered.

The example produces total costs of 13,000 and 23,000 USD minor units. It records one and two controls covered, respectively, producing ratios of 13,000 and 11,500. The tool reports the supplied evidence; it does not infer control quality, rank risk, or select an option. Exit 0 reports a comparison; exit 2 rejects invalid or noncomparable inputs.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
