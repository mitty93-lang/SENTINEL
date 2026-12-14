# ModelReviewGate 0.1.0

Prepare an offline release evaluation from aggregate model quality counts already gathered by the owner. One row per dated version and metric identifies pass and sample counts. Each required metric sets a minimum denominator, minimum pass rate in basis points, and maximum allowable drop from the baseline. The latest eligible rows must be fresh and unambiguous. The full output includes evidence IDs, counts, exact rational pass rates and actionable blocker codes. This does not run a model, access user data, or certify a release; baseline and candidate must use equivalent evaluation design.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-15-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
