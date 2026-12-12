# SENTINEL Detector Outcome Evaluator v0.1.0

Measure detector performance against labeled benign fixtures. The tool groups outcomes by detector, computes true and false positives and negatives, and lists the cases behind mismatches. It reads labels and observations; it does not execute rules or attack techniques.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Python 3.10+; no dependencies. Run `python tool.py example.csv --fail-on-mismatch`. Supply CSV columns case_id, detector, expected, observed; labels are 1 for an expected or observed signal, 0 for none. Case IDs must be unique within each detector. Metrics with zero denominators are null. Exit 1 indicates mismatches only when the option is supplied; exit 2 is invalid input. JSON is sent to stdout. Attribution and errors go to stderr.
