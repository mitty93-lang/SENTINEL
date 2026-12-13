# SpendFrame 0.1.0

**Compare reported expenditure without counting missing cells as zero.** SpendFrame reviews a saved grid of quarterly aggregate spending by category and currency. It emits a whole-period total only once each declared category has a reported amount and compares categories across the selected periods only when both amounts are present. Use it for retrospective oversight reporting, not for vendor comparison or purchasing decisions.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-18-03, Aggregate expenditure analysis.

```sh
python tool.py example.json > expenditure-review.json
```

Use Python 3.10+ and the exact JSON fields in the sample. Declare periods (YYYY-Q1 to Q4), your category aliases, and uppercase three-letter currency codes. Export a single cell for each known category/quarter/currency combination. Reported cells are nonnegative integers in the currency's minor units; observed zero is a real reported value. Use null for explicitly suppressed cells; omitted cells count as missing. Include only amounts measured on the same basis and disjoint categories within each currency and quarter. Compare successive selected periods; the output always names the start and end periods. It does not assume they are consecutive calendar quarters.

The report carries the input SHA-256, completeness counts, complete totals and category changes. It does not emit transaction or provider records, absolute amounts for incomplete periods, exchange rates, market-size estimates or cross-currency totals. Check publication privacy and related releases separately. Exit 0 emits the report; 2 rejects malformed input. Caps: 12 quarters, 16 currencies, 256 categories, 10,000 cells and 8 MiB. No network access or service changes.
