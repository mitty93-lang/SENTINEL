# CounterContinuity 0.1.0

Compare two saved local [Prometheus text-format](https://prometheus.io/docs/instrumenting/exposition_formats/) snapshots for explicitly required counter names. Bounded subset: declared counters, unlabeled nonnegative integers and no sample timestamps. Reports exact delta, decrease or missing evidence. A decrease can be a reset or input mismatch; it does not establish cause or assess detection quality. Uses a local JSON envelope, no network or service changes.

Run `python tool.py example.json` with Python 3.10+. Exit 0 passes, 1 signals review, 2 invalid/unsupported input. No scrape endpoints, alert rules, target data or environment access.

SEN-OF-19-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
