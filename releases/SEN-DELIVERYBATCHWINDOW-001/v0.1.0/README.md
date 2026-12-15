# DeliveryBatchWindow v0.1.0

Reconcile a declared aggregate evidence batch cadence against saved receipt timestamps. Counts missing, duplicated and off-grid batches without reading or exporting event bodies. Each declared interval is inclusive at the start and exclusive at the end. Receipts refer to scheduled batch timestamps, not arrival timestamps.

Run `python -I tool.py example.json` with Python 3.10+. Supply UTC minute timestamps and a fixed positive cadence that divides each observation window exactly. The fixture counts three 15-minute batches; removing the middle receipt flags 10:15 UTC as the first missing batch. Exit 0 all slots matched once; 1 review; 2 invalid. This does not query collectors, diagnose outages or change detection rules.

Catalogue SEN-OF-19-03, detection engineering assessment offline evidence extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
