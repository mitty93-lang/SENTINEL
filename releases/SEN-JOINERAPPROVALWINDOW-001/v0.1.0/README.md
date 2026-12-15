# JoinerApprovalWindow v0.1.0

Reconcile the request, independent approval, eligibility and activation receipts for onboarding. Flags activations that lack an approval or precede the recorded eligibility, self-review and missing evidence after the eligible start. It never contacts or changes accounts and does not read entitlements, credentials or personal names.

Run `python -I tool.py example.json` with Python 3.10+. Use opaque IDs and minute-resolution UTC timestamps. The sample shows an independently approved request activated after 08:00 UTC eligibility. An activation at 07:59 UTC produces a review flag; a receipt after the packet’s as-of time is invalid. Planned future requests are explicitly marked pending. Exit 0 no review flags, 1 review, 2 malformed input.

Catalogue SEN-OF-10-01, identity security assessment documentary extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
