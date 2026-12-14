# DataPurposeSlate 0.1.0

DataPurposeSlate helps reviewers qualify declared data handling before a documentation-assistant release. Give it opaque inventory labels, allowed purposes, retention maxima and a signed-off revision receipt. It pinpoints which declarations exceed policy and whether the review is timely and independent. It never receives data contents, prompts, model responses, connectors, credentials or runtime actions.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-15-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
