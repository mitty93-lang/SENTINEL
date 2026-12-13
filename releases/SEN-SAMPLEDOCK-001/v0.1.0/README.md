# SampleDock Corpus Register 0.1.0

SampleDock helps documentation and training teams assemble practice libraries without double-counting copied documents or mixing practice with evaluation samples. Supply a metadata inventory for benign text documents. The report groups equal recorded SHA-256 values, preserves each source label, picks a stable representative for eligible groups, and holds a group when approval, license, size, media or partition information conflicts.

## Run
```sh
python -B tool.py example.json > report.json
python -B -m unittest discover -v
```

Python 3.10+ and standard library only. Exit 0 means all groups are ready, 1 means valid input includes held groups, and 2 means invalid input. Ready bytes count one recorded copy per ready digest. The report records the exact input digest. The program leaves your inventory unchanged.

Supply JSON with integer schema 1, a licenses array of 1–512 distinct allowed lowercase labels, and 1–20,000 records in at most 8 MiB. Each has a unique id, lowercase hexadecimal sha256, integer size in bytes (1–1 GiB), media (text-plain, text-csv, or application-json), partition (reference, practice, or evaluation), source and license labels, and literal boolean approved. IDs and labels allow lowercase letters, digits, hyphens and underscores, 1–64 characters starting with a letter or digit. For consistent duplicates, the first record ID in lexical order is the representative. Held groups have no representative.

The CLI compares recorded metadata only. It does not read or run sample files, verify recorded file digests, interpret license terms, or modify an archive. The register gives teams inspectable eligibility and deduplication rules without sharing the underlying sample documents.

Catalogue: SEN-CY-06-01 Input corpus management. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
