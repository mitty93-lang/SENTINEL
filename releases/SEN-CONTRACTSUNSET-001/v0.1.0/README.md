# ContractSunset 0.1.0

ContractSunset helps API maintainers decide whether the documented notice and consumer handoffs support retiring a contract revision. Supply an opaque contract and consumer roster, dates, and revision-bound acknowledgments. The offline report shows whether notice met the stated policy and which consumers are absent, blocked, late or tied to a different revision. It neither connects to APIs nor reads traffic, endpoint inventories, request data, or credentials.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-08-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
