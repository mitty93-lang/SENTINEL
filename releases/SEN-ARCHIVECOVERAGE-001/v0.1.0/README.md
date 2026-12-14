# ArchiveCoverage 0.1.0

Estimate how well documentary archive receipts cover an explicit UTC retention window. A source only counts once at any instant even if its receipts overlap. Intervals are half-open; the report identifies exact spans below the declared number of distinct sources. It does not inspect data, authenticate receipts or establish physical copy independence beyond the supplied IDs.

Run `python tool.py example.json` on Python 3.10+. 0 means adequate declared coverage, 1 gaps, 2 malformed input. No archive payloads, endpoints or live services.

SEN-OF-11-01; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
