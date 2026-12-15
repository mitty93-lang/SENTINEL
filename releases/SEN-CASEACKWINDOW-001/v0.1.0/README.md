# CaseAckWindow v0.1.0

Review acknowledgment time for redacted administrative intake records. Distinguishes on-time, late, still-pending and overdue acknowledgment using an explicit as-of timestamp and a supplied service window. It processes no vulnerability reports, assets, recipient identities, communications or technical findings.

Run `python -I tool.py example.json` with Python 3.10+. Use opaque local labels, UTC minute timestamps and elapsed-minute service windows. It uses elapsed time, not business hours or holidays. The example includes a receipt at 45 minutes against a 60-minute limit and a pending receipt that is still within the window. Moving the second intake earlier makes it overdue. Exit 0 within window; 1 late or overdue; 2 malformed evidence.

Catalogue SEN-OF-03-03, coordinated disclosure administration extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
