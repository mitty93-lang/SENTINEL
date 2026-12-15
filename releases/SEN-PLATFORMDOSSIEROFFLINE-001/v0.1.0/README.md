# PlatformDossierOffline v0.1.0

A complete local review workflow for **one saved Windows posture snapshot**. It joins authorization-scoped Secure Boot query outcomes, redacted Device Guard/VBS and per-volume BitLocker projections, and English System-row audit policy CSV. An independent routing policy lists the exact required scope and review owners. The report distinguishes absent, malformed, stale, disabled, conflicting, unsupported, or policy-excluded evidence; exclusions are never counted as passed. It produces an owner review queue and quiet structured output.

Run with Python 3.10 or newer. Extract into a local folder, then run `python make_review_fixtures.py` to create the documented representative case. From that folder run:

```sh
python -I tool.py review-fixture/manifest.json review-fixture/routing.json --manifest-sha256 "$(sha256sum review-fixture/manifest.json | cut -d' ' -f1)" --routing-sha256 "$(sha256sum review-fixture/routing.json | cut -d' ' -f1)"
python -m unittest test_integration -q
```

For actual local use, obtain the exact manifest and routing digests independently from the authorized reviewer. Place redacted export files beside the manifest, with per-source hash and UTC observation time. Use exact uniquely named file basenames. Output reports digest agreement, not authenticated collection origin, live enforcement or production fleet readiness. Exit 0 all required declared controls meet policy; 1 review; 2 malformed envelope or integrity pin.

The included inputs are original synthetic examples conforming to the linked Microsoft documentation, not captured device evidence. The Windows acquisition script is not part of this release. It performs no live system, credential, target or network operation. Scope SEN-OF-12-03/D12: isolated saved-export assessment only. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
