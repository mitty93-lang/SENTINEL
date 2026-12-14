# TabletopAccess 0.1.0

Prepare a paper rehearsal plan for discussion-only records handling training. Each cohort declares a minimum capacity, formats, and required support roles. Each proposed session carries a date, capacity, prepared formats and role assignments. The report shows coverage by cohort, per-session blockers, and potential facilitator team collisions when a team is assigned to two sessions on one date. Same-day sharing is a conservative review item rather than proof of overlapping times. No invitations, participant details, simulated attacks, automation or external actions.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-16-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
