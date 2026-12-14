# NoticeHandoff 0.1.0

Produce a revision-bound offline disclosure coordination worksheet from opaque case, draft, party and receipt labels. Each case lists required parties, the current draft and its coordination deadline. Saved decisions are agree, hold or abstain, dated using ISO dates. Only the most recent date for each party on the current draft counts. Future and older-draft decisions are not applied; equal-date disagreement is visible. Output contains required parties still needing a decision, explicit holds, days to deadline and evidence labels. No notice text, vulnerability details, recipients, publishing, or outbound communications.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-21-03. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
