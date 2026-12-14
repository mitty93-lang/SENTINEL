# CheckpointReview 0.1.0

CheckpointReview reconciles declared application-source review checkpoints with per-component revision receipts. Release coordinators can see which reviews are absent, held, waived, self-approved, or attached to an old revision. Opaque labels are sufficient. This is review administration: it never loads source code, derives findings or touches application environments.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-08-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
