# ToolEpoch 0.1.0

**Find installed software nearing its support deadline.** ToolEpoch compares saved inventory entries with reviewed lifecycle dates. It matches the exact product, channel, and version so a long-term support date does not accidentally apply to a standard release.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Catalogue SEN-CY-01-03, Technology inventory.

Run with Python 3.10+:

```sh
python tool.py example.json > support-review.json
```

The example has two installations of the same version in two channels. The standard channel ends within 30 days and the long-term channel does not. Copy the sample's exact fields to use your local inventory. Use a pseudonymous system ID instead of a hostname or address, and a local receipt ID for each approved lifecycle source. Product, channel, and version strings use lowercase ASCII letters, digits, underscores, dots or hyphens; IDs omit dots. No version normalization or range guessing occurs. Dates are YYYY-MM-DD, and the support date is inclusive. Set the review horizon to 0–365 days. Missing lifecycle data is reported as unknown rather than unsupported.

Exit 0 means all supplied installations are supported beyond the horizon. Exit 1 emits review findings; exit 2 rejects invalid data. Output includes the input SHA-256 and receipt IDs. Keep source evidence current and separate entitlements by channel where relevant. No devices are queried or changed, and the tool does not look up advisories, validate licenses or prove support without the approved records. Up to 20,000 rows per list and 8 MiB per packet.

Reference: [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), CM-8 system component inventory.
