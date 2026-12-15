# MemoryIntegrityReceipt v0.1.0

Compare redacted saved Windows Device Guard declarations for Memory Integrity configured, Memory Integrity running, and virtualization-based security running. A configured flag does not count as a running service. Reports unknowns or inconsistent declarations for review. No Windows device, credential, or firmware interaction.

Run `python -I tool.py example.json` with Python 3.10+. Reduce an authorized saved receipt to the three named fields and an opaque label. Missing values use null; arrays contain distinct integer service IDs. The sample passes with service ID 2 in both arrays and VBS status 2. Removing service ID 2 from the running array triggers review even when VBS is still reported running. Exit 0 documentary check passed, 1 review, 2 invalid input.

[Microsoft Learn: memory integrity field reference](https://learn.microsoft.com/en-us/windows/security/hardware-security/enable-virtualization-based-protection-of-code-integrity). Catalogue SEN-OF-12-03, platform assurance assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
