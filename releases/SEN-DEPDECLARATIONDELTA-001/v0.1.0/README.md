# DepDeclarationDelta v0.1.0

Review license declaration changes between two saved, normalized dependency inventories before publishing a release. A receipt must match exact prior and current component versions and declarations. The report flags newly added dependencies, missing declarations and stale or mismatched receipts. Removed dependencies are identified without opening any source or package.

Run `python -I tool.py example.json` with Python 3.10+. Use the bundled JSON shape with a unique local component label, version, and exact declared license text; null means missing. The fixture records a codec declaration change and a separate parser version bump without declaration change. Changing the receipt's target version to 2.1.1 flags the mismatch with the 2.1.0 inventory. Exit 0 no review items, 1 review items, 2 invalid. The tool compares declarations as text and does not interpret expressions, establish compatibility, verify provenance, or make a legal determination.

Catalogue SEN-OF-07-02, software composition assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
