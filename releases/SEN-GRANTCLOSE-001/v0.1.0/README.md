# GrantClose v0.1.0

GrantClose checks whether an owner’s access cleanup actually closed each finding and whether any scope lost evidence. It compares independently pinned expected grants, an original observation and a later corrected observation. It creates an owner-routed decision with closed, persisting, new or unverified findings. It does not contact directories, grant or revoke access, or authenticate evidence producers; SHA-256 proves bytes only.

## Run it

`python3 grantclose.py --policy policy.json --policy-sha256 POLICY --before before.json --before-sha256 BEFORE --after after.json --after-sha256 AFTER`

Use Python 3.10+. The three pin values are supplied by the operator via an independent trusted channel. Never derive a purported trusted pin from an untrusted export. Inputs each max 8 MB; UTC timestamps use seconds and Z. Exit 0 means closed, 1 means held, 2 means rejected input. JSON goes to stdout; attribution and generic rejection go to stderr.

Policy: exact keys `campaign`, `max_age` (seconds at cutoff for each observation), `cutoff`, `scopes`. Each policy scope has `scope`, `owner`, `required`, `forbidden`; grant arrays contain exact two-element [subject,role] pairs. All observed grants absent from required are findings; explicitly forbidden grants are distinguished from undeclared grants. This is an exact grants model, not role inheritance expansion or an identity-provider export adapter.

Observations: exact keys `campaign`, `observed`, `scopes`. Each observational scope has `scope`, `complete`, `grants`. Baseline must precede recheck. Missing, partial and stale scopes cannot prove closure. A completely observed empty scope is different from an absent scope. Keep all required policy scopes in the freeze and use independently checked completeness declarations. Opaque uppercase IDs minimize normal output but do not anonymize a record if other local mappings exist.

`python3 -m unittest -v` runs the clean scenarios. All inputs are original, fictional metadata. See [NIST SP 800-53 Rev. 5](https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final), AC-2, for account management and periodic review context. This is a bounded local assessment slice under SEN-OF-10-03, not a certification or production integration.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY
