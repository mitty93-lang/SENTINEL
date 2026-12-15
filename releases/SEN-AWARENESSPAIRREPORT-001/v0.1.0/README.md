# AwarenessPairReport v0.1.0

Summarize a discussion-only awareness session's before/after quiz scores using local pseudonymous pairing tokens. Calculates exact matched mean change, counts of improvements, ties and declines, and separate attrition counts. Flags sessions below the configured paired sample minimum or above the permitted unmatched share. It never emits participant tokens or contacts learners.

Run `python -I tool.py example.json` with Python 3.10+. Supply equivalent assessments with the same score scale. The bundled sample has four matches from five unique tokens, two improvements, one tie, one decline and mean change 3/4 points. Removing a remaining follow-up makes the unmatched share exceed 20%. Exit 0 meets evidence coverage policy, 1 review needed, 2 invalid. The summary is descriptive, does not establish causality, and should not be shared for small or identifiable groups.

Catalogue SEN-OF-16-02, awareness exercise administration extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
