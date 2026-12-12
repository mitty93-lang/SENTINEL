# SENTINEL Toy Parser Conformance Runner v0.1.0

SEN-FUZZ-001: Verify the bundled, project-owned color-tile grammar with bounded synthetic cases. The runner checks all 90 valid color/shape/count combinations and nine invalid examples. It checks exact parse/render agreement and reports failures by case.

```
python tool.py
python -m unittest -v
```

Python 3.10+, standard library. Exit 0 means every checked tile passed; exit 1 reports a conformance failure. This runner tests only the included toy grammar. It does not accept external executables, parser targets, arbitrary corpora, or network input.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
