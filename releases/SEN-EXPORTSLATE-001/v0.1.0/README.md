# ExportSlate Public Symbol Review 0.1.0

ExportSlate helps library maintainers compare pre-existing declarations of their intended public interfaces across releases. It reports added symbols, missing symbols, kind changes and changed declared signature digests for each platform. An exact, in-date deprecation receipt can cover a removal; it cannot approve a changed interface. It never opens a binary or extracts symbol information.

```sh
python -B tool.py example.json > symbol-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means no declaration needs review, 1 means an unauthorized removal or a changed declaration, and 2 means invalid input.

Supply JSON up to 8 MiB with integer schema 1, ISO calendar as_of date, before, after and deprecations. Each list has at most 20,000 records. Export rows contain symbol (ASCII identifier, including upper/lowercase letters, underscore and digits after the first character), platform (lowercase label), kind (function or data), and signature_sha256 (recorded public declaration digest). Deprecation rows contain platform, symbol, prior_signature, receipt, starts and ends. All hashes are 64 lowercase hexadecimal digits, and approval dates are inclusive. Export keys are exact platform/symbol pairs, not combined across platforms.

Use declarations exported by your authorized public release process. This compares saved metadata only; it does not verify actual exports, runtime behavior, binary compatibility, signatures or approval authenticity.

Catalogue: SEN-CY-07-04 Symbol metadata analysis. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
