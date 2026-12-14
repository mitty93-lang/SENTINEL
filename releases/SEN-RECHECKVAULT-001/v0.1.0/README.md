# RecheckVault
Checks that an existing redacted documentary retest receipt is tied to the expected case and new artifact digest. An unchanged artifact, missing evidence, mismatched case or evidence for the wrong revision needs review. No files referenced by the register are opened; this checks saved declarations, not actual testing or remediation.
Run `python tool.py example.json` (Python 3.10+). Supply the JSON shape in the example, with 1–20,000 records and lowercase 64-digit SHA-256 declarations. Optional receipt digest and evidence case use null for missing evidence. Exit 0 means all evidence is bound; 1 means review; 2 means invalid input.
Catalogue SEN-CY-02-04. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
