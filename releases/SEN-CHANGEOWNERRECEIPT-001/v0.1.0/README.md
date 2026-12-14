# ChangeOwnerReceipt 0.1.0

Join Git changed-path exports with explicit folder ownership and independent review receipts for the exact candidate revision. The most specific matching path-component prefix wins. Reports counts per scope and does not echo individual paths or read the repository. Use a trusted locally produced list; the tool cannot authenticate the Git revision or completeness of the list. Only ASCII relative path labels are supported.

Run `python tool.py example.json`; exit 0 passes, 1 requires review, 2 rejects invalid input. No Git processes, files specified by the labels, or network connections are used by the tool.

SEN-OF-08-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
