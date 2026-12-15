# BootQueryReceipt v0.1.0

Reconcile saved Windows Secure Boot query outcomes against a required opaque system inventory and explicit freshness criteria. Separates a saved disabled result from denied, unsupported, unrecognized, stale, and missing evidence. An earlier enabled result does not replace the newest error.

Run `python -I tool.py example.json` with Python 3.10+. Use the sample JSON shape with one UTC calendar date per system observation, literal True or False as strings, or a short redacted error summary. The documented English errors are recognized exactly; other summaries are not echoed. The sample passes with two current enabled receipts; replacing one with an access-denied error routes it to review instead of marking it disabled. Exit 0 current enabled receipts, 1 review, 2 malformed evidence. The tool never queries the host or changes a firmware setting.

[Microsoft Secure Boot query field reference](https://learn.microsoft.com/en-us/powershell/module/secureboot/confirm-securebootuefi). Catalogue SEN-OF-12-03, platform assurance assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
