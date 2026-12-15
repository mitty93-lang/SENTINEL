# RoundedShareAudit v0.1.0

Verify whether rounded percentages in an aggregate market table can come from integer counts with a stated denominator. Reports all possible count intervals for each category and whether mutually exclusive, exhaustive categories can sum to the denominator. Works offline on supplied aggregate values only.

Run `python -I tool.py example.json` with Python 3.10+. Provide the table’s denominator, decimal places (0 through 4), and exact displayed percentages as strings. The rounding rule is decimal nearest with ties up. Do not use overlapping categories, suppressed cells, or weighted surveys. The example’s 46.2%, 30.8%, and 23.1% sum to 100.1% as displayed, yet exactly six, four and three observations are feasible. Replacing 30.8% with 38.5% makes the aggregate impossible because counts would total fourteen. Exit 0 feasible, 1 review, 2 invalid.

Catalogue SEN-OF-18-01, aggregate market research extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
