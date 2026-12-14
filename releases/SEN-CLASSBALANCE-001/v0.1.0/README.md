# ClassBalance 0.1.0

ClassBalance reconciles internal asset counts without processing individual inventory records. Give it two class-level snapshots plus recorded acquisition, retirement and transfer totals. It compares movement-adjusted counts and identifies missing inventories, unexplained differences and steward self-confirmation. No serial numbers, host addresses, physical locations, asset probes or external records are accepted.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-01-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
