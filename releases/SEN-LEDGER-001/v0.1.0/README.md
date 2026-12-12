# SENTINEL Public Disclosure Ledger v0.1.0

SEN-LEDGER-001: Organize cited public annual aggregate disclosures. Group records by the same publisher, series, reporting scope, and unit. Compare adjacent annual counts within each group and preserve every citation. The ledger never sums separate series or treats skipped years as zero.

```
python tool.py ic3-complaints.json
python -m unittest -v
```

Python 3.10+, standard library. Supply a JSON list with `publisher`, `series`, `scope`, `unit`, integer `year`, nonnegative integer `value`, and a citation URL in `source`. Use stable identifiers to distinguish incompatible measures. The tool validates input shape and URL syntax offline; the operator checks the statistics and source comparability. Exit 0 emits a report and exit 2 rejects invalid inputs.

The example compares FBI IC3 annual complaint totals in [2024](https://www.fbi.gov/contact-us/field-offices/atlanta/news/the-fbi-released-its-internet-crime-report-2024) and [2025](https://www.fbi.gov/news/press-releases/cryptocurrency-and-ai-scams-bilk-americans-of-billions). The 149,065 increase measures complaints received, not an independently verified change in incidents or victims.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
