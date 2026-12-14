# VDPDuty 0.1.0

VDPDuty helps vulnerability-disclosure program administrators qualify a duty handoff without handling reporter identities or technical findings. It joins dated duty rosters with revision-bound acknowledgment, fallback and policy review receipts, checks freshness and backup independence, and reports actionable reasons for review. This offline command only accepts declared administrative metadata: it does not receive reports, send messages, contact targets or evaluate findings.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-21-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
