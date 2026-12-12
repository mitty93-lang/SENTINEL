# SENTINEL SARIF Findings Merger v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Development assistance: Clueweld (ChatGPT). Release SEN-IMPORT-001; market capability SEN-CY-23-02, Evidence import/export.

Combine 2–8 local SARIF 2.1.0 exports for the **same project and path layout** into a compact JSON findings index. This is an import adapter and deduplicator, not a SARIF writer or a scanner.

```sh
python tool.py source-a.sarif source-b.sarif > findings-index.json
python -m unittest -v
python package.py
```

The sample combines three observations into two finding groups. The repeated blank-line finding retains both source SHA-256 digests, run/result positions and the conflicting note and warning levels. The matching key is exact tool name, rule ID and normalized local path/region set; imported reports with identical bytes are counted once. Findings lacking a complete matching key stay separate. Tool extensions and deeply nested related locations are not used for matching. SARIF URI bases and absolute locations are not resolved; paths from inline or indexed repo-relative artifact locations are supported. The merger does not open source paths, include message text or snippets, or run any assessment software.

Python 3.10+, standard library only. Each file is limited to 8 MiB; at most 100,000 results are accepted. Exit 0 means the index was written; exit 2 rejects malformed input without partial output. The index may still contain relative filenames and tool/rule names. Treat it as assessment data.

[Provenance](PROVENANCE.md) · [License](LICENSE) · [Test evidence](TEST-RESULTS.txt)
