# GraphInventory 0.1.0

Compare two locally supplied CycloneDX JSON dependency inventories during defensive release review. Graph edges resolve against document-local references; exact package URL text provides identity across revisions. Changes are listed separately for direct, transitive and unlinked components. A missing row or unresolved reference is a data error; every leaf needs an explicit empty edge list. Supports an application root and flat PURL-bearing component inventories, not full CycloneDX validation or vulnerability assessment. See the [CycloneDX standard](https://cyclonedx.org/specification/overview/).

Run `python tool.py example.json` (Python 3.10+); JSON envelope contains `before` and `after` CycloneDX documents. Exit 0 means unchanged categories, 1 means inventory changes, 2 means unsupported input. No package loading, network or remote data.

SEN-OF-07-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
