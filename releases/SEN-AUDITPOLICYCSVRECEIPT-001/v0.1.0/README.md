# AuditPolicyCsvReceipt 0.1.0

Compare saved Windows audit policy CSV values with an explicit local policy. Supports the Microsoft-documented English CSV header and System rows in the bounded numeric subset 0–3; non-System rows are counted but not evaluated. Join on normalized GUID, label output with caller aliases, and never report machine names or account values. A declarative export does not show whether events were logged in practice. No auditpol invocation, updates, or remote access. [Microsoft CSV format](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-gpac/6494a0f2-8a16-40e2-b87d-328be7d732e0).

Python 3.10+: `python tool.py example.json`; exit 0 matches, 1 review, 2 unsupported. Synthetic single-host fixture included.

SEN-OF-12-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
