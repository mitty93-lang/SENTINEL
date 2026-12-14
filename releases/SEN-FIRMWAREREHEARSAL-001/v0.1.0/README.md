# FirmwareRehearsal 0.1.0

Reconcile staged administrative firmware rollout evidence without opening images or accessing systems. Configure an opaque release label, ordered stage records with optional preceding stage, minimum observed counts and success thresholds in basis points, and evidence age. Supply dated aggregate records and a documented rollback-verification boolean. The report flags stale or contradictory evidence, inadequate sample sizes, missing rollback evidence and incomplete predecessor stages, without claiming that declared rollback evidence establishes real recovery.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-12-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
