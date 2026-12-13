# ClosureCurve 0.1.0

**Measure time to close disclosure cases without dropping the cases still open.** ClosureCurve accepts counts by elapsed days, estimates the fraction closed by selected dates, and reports a median only when supported. Use it for aggregate oversight and process improvement alongside queue size and case quality.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue SEN-CY-18-04, Disclosure lifecycle statistics.

## Run it

Python 3.10+, standard library only:

```sh
python tool.py example.json > closure-estimates.json
```

The example's six cases include three still open when observation ended. The estimated closed fraction reaches 55.56% at day three. Day 30 has no estimate because observation ended earlier.

## Prepare counts

Export JSON with exact fields from the example. Under `durations`, give one non-empty row per elapsed day. `closed` is the number closing at that age; `censored` is the number still open when their observation ended at that age. Keep a common intake definition, outcome definition and cutoff. Count each case once. Use whole days 0–3,660 and at most 100,000 cases. Specify 1–50 distinct `horizons` to report. Records must contain counts only, with no names, source reports, hosts or investigation details.

The Kaplan–Meier estimate treats closures as events. For ties within one elapsed day, closures count before censoring. The report gives one minus the estimated unresolved fraction, uses exact fractions for the median threshold, and shows the median as null if fewer than 50% are estimated closed in observed follow-up. Horizons beyond observation are also null. ClosureCurve does not fit extrapolations or infer future SLA performance. Censoring should not select systematically faster or slower cases; check cohort selection before comparing rates. An aggregate report is not anonymous merely because no IDs appear: review small cohorts before sharing publicly. Exit 0 emits JSON, 2 rejects input. No network or remote state changes.

Method: [NIST Engineering Statistics Handbook, Kaplan–Meier approach](https://www.itl.nist.gov/div898/handbook/apr/section2/apr215.htm).
