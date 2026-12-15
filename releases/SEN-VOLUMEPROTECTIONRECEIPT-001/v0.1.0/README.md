# VolumeProtectionReceipt v0.1.0

Review redacted saved BitLocker volume status summaries against required opaque volume labels. Distinguishes a fully encrypted volume from protection currently being on, and flags missing receipts or unknown fields. It does not inspect a Windows machine, unlock volumes or receive key or protector material.

Run `python -I tool.py example.json` with Python 3.10+. Use the example JSON shape, independently supplied required volume IDs, and only the three status fields listed. Do not include raw exports, mount points, recovery keys or protector identifiers. The sample passes with both volumes fully encrypted, 100%, protection On; changing the first protection flag to Off fails even though encryption remains 100%. Exit 0 every required volume meets declaration criteria; 1 review; 2 invalid.

[Microsoft Learn field reference](https://learn.microsoft.com/en-us/powershell/module/bitlocker/get-bitlockervolume). Catalogue SEN-OF-12-03, platform assurance assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
