# BidReceipt 0.1.0

Checks read-only assessment procurement bid submissions for declared mandatory document categories. No scoring of suppliers, contacting vendors, or accepting bids. Each supplier row supplies only an opaque ID and list of document labels; a missing required label triggers a review.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-20-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
