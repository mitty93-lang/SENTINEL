# SENTINEL Firmware Evidence Comparator v0.1.0

Compare two read-only evidence files acquired separately by the operator. It computes SHA-256, counts bytes that differ at corresponding offsets, and reports contiguous ranges of changed blocks without exposing file contents.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Use Python 3.10+ and run `python tool.py baseline.txt candidate.txt --block-bytes 256`. Supply a trusted baseline and a candidate, each a regular file up to 2 GiB. Offsets are zero-based, range ends are exclusive, and changed ranges cover whole comparison blocks. The tool treats insertions as offset shifts and does not identify their semantic cause. It does not acquire, execute, disassemble, or certify firmware. Exit 0: byte match. Exit 1: difference. Exit 2: input or read failure. The JSON report goes to stdout.
