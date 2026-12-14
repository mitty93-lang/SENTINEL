# ControlCrosswalk 0.1.0

Reconciles abstract assessment-control labels from a local administrative receipt export against a separately declared one-to-one crosswalk. No evidence contents or platforms are accessed. Missing mappings need attention; duplicate or many-to-one mappings are rejected.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-23-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
