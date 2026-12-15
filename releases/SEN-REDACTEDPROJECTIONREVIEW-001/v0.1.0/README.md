# RedactedProjectionReview 0.1.0

Compare two local, keyed flat JSON datasets: an original and an export intended to retain only a declared set of fields with exact unchanged values. Flags missing/extra records, carryover fields and changed values using counts only. Record order does not matter. Supports simple strings, integers, booleans and null. This is field-level projection verification, not anonymization or proof that retained values contain no sensitive content. Use fictional or approved sanitized evidence only. No files discovered, model runs, endpoint interaction, or data collection.

Run `python tool.py example.json` with Python 3.10+. Exit 0 matches policy, 1 flags a difference, 2 rejects invalid input.

SEN-OF-15-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
