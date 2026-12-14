# RobustnessReceipt 0.1.0

RobustnessReceipt reconciles two saved runs of ordinary product acceptance tests against a declared inventory of expected outcomes and elapsed-time ceilings. It shows baseline and candidate results, flags absent or skipped cases and budget overruns, and calculates paired timing changes. Supply saved summaries and opaque case labels only; no inputs, executables, target details, crash artifacts, or test generation are involved.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-06-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
