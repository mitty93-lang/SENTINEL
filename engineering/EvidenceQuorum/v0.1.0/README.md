# EvidenceQuorum v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC

Input [required votes, control-to-reviewers map]. Return votes missing per control after removing repeated names. Counts supplied evidence only.

Python 3.10+ standard library. PowerShell example from this folder

    '[2, {"A": ["R", "R"], "B": []}]' | python main.py
    python test.py

Expected JSON output

    {"A": 1, "B": 2}

See cases.json for input/output pairs. A null expected result means invalid input and exit code 1. Offline engineering candidate for SENTINEL.
