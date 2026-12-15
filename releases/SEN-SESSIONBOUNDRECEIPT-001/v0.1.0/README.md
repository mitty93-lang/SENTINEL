# SessionBoundReceipt v0.1.0

Compare saved administrative session duration declarations to a supplied maximum idle and absolute duration. An idle receipt does not stand in for an absolute expiry receipt. A separate declaration must confirm that absolute expiry requires reauthentication. Reports unknowns and mismatches without reading any session data.

Run `python -I tool.py example.json` with Python 3.10+. Use the bundled JSON layout with opaque profile IDs, positive durations in minutes, and true/false/null reauthentication declarations. An unknown setting or missing receipt is null, never zero. The fixture passes with 10-minute idle and 480-minute absolute expiry; removing the absolute declaration triggers review. Exit 0 documentary policy met, 1 review, 2 invalid. This tool does not check timeout enforcement, read credentials, or contact an application.

Catalogue SEN-CY-10-01, documentary access policy evaluation extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
