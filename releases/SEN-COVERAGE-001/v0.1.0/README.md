# SENTINEL Line Coverage Union v0.1.0

Combine existing Cobertura XML reports for the same source revision. The tool counts each declared filename and line once and marks the line covered when any supplied report records a hit. It emits JSON with exact input hashes or an LCOV line trace.

```sh
python tool.py example-unit.xml example-integration.xml > union.json
python tool.py example-unit.xml example-integration.xml --format lcov > union.info
python -m unittest -q
```

Supply consistent relative filename labels. The tool does not read or check source files, follow XML references, execute tests, or infer unreported lines. It considers only lines on class-level lists, not duplicated method-level lines. LCOV counts are binary flags, not aggregated execution counts. This is line coverage only, not branch or function reporting. Confirm all reports refer to the same revision and source root before interpreting the union.

Python 3.10+ standard library. Up to 16 reports of 2 MiB each and 250,000 line declarations total. UTF-8 XML, with the conventional Cobertura external declaration stripped without looking it up; other DTD/entity declarations are rejected. Capability SEN-CY-06-02.

[Design provenance](PROVENANCE.md) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
