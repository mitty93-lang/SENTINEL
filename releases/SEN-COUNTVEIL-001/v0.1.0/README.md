# CountVeil 0.1.0

Prepare a flat transparency table without printing exact low counts. CountVeil checks that an approved list of categories and the incoming counts match, replaces values below a configurable floor with a suppression marker, and exports JSON or CSV. It fits an oversight team's workflow for drafting periodic procurement or assessment activity reports.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Catalogue SEN-CY-24-04, Transparency reporting.

## Run the example

Python 3.10+, no external dependencies:

```sh
python tool.py template.json example.json --prior prior.json --format csv > table.csv
```

The sample suppresses one cell below the floor and another whose count changed by less than the floor compared with the supplied earlier period. It keeps the third count. Omitting `--prior` applies the count floor alone.

## Supply your files

- The template needs schema (integer 1), a report ID, `minimum` (3–500) and a fixed ordered list of 2–10,000 approved cell IDs. Assign cells from a single flat, disjoint classification. Do not encode totals, overlapping categories or sensitive labels as ordinary cell IDs.
- Each counts file needs schema, `period` (YYYY-MM or YYYY-Q1 through YYYY-Q4) and `counts` mapping each template ID to a non-negative integer. Missing counts are errors and explicit zeros are suppressed. IDs are 1–64 lowercase ASCII letters, digits, hyphens or underscores starting with a letter or digit; no arbitrary text is copied into the report.
- Optional earlier counts must cover the same cells at the same period granularity and remain private. The optional rule masks nonzero absolute changes smaller than the floor. No prior values or changes are included in output.

JSON uses null and CSV uses “suppressed.” Output omits totals, subtotals, input digests and percentages. Exit 0 writes a draft; exit 2 rejects an input with no draft. No raw observations, personal identifiers, or service connections are needed. Outside totals, overlapping reports, or alternative publications can still reveal suppressed information. Review the final publication against those sources. This is not differential privacy or de-identification certification.

Research context: [ONS statistical disclosure guidance](https://www.ons.gov.uk/methodology/methodologytopicsandstatisticalconcepts/disclosurecontrol/policyonprotectingconfidentialityintablesofbirthanddeathstatistics), on low counts, totals and differencing. CountVeil does not implement an ONS publication policy.
