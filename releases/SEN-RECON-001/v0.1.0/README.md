# SENTINEL Asset Inventory CSV Normalizer v0.1.0

Convert authorized local inventory CSV exports to deterministic JSONL, sorted by asset ID. Normalizes host names, IP literals, owners and semicolon-separated tags. Duplicate IDs and conflicting aliases stop conversion before records are emitted. No discovery scans, DNS queries or network access.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.csv` with Python 3.10+. Required headers: id/asset_id/device_id and host/hostname/computer_name. Optional: address/ip/ip_address, owner/asset_owner, tags/labels. Header case and spacing are normalized. Input is UTF-8 CSV; output is JSONL on stdout, attribution and count on stderr. Exit 0 succeeds; exit 2 indicates invalid input.
