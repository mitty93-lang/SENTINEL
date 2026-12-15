# RecoveryPointTimeline 0.1.0

Review a bounded UTC window of locally saved recovery-point verification receipts. Reports the longest gap from the window start through observed distinct recovery points, and the trailing age of the latest point. Rejects impossible verification chronology. Receipts are declared evidence, not a live recovery test or a guarantee of recoverability. No files, cloud services, devices or network accessed beyond reading the supplied input.

Python 3.10+: `python tool.py example.json`; exit 0 within threshold, 1 review, 2 unsupported input.

SEN-OF-11-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
