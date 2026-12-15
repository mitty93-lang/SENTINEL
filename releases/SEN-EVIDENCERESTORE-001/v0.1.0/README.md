# EvidenceRestore v0.1.0

Offline SEN-CY-17-02 telemetry evidence restoration review. Freeze independent expected source and slot coverage, compare a PIN-verified baseline with a later recheck, and route gap/retention/absence findings to opaque owners. Each source keeps its expected slots even if the later export disappears. It issues owner actions and keeps evidence status distinct from observed retention loss. Pins establish byte identity, not source authenticity.

Run `node coverage.mjs POLICY.json POLICY_SHA256 BEFORE.json BEFORE_SHA256 AFTER.json AFTER_SHA256`. Uses Node 18+. Scope: integer common ticks, start inclusive/end exclusive. Policy specifies expected sources and owner IDs plus asOf/maxRecheckAge in those same ticks. Snapshots carry an ordered observation tick, per-source slots and declared retainedFrom. Supplying an old export, lost source or gap holds (exit 1); wrong pin, duplicate slot or reversed order rejects (exit 2); finite expected fully observed ranges succeed (exit 0). No detection sensor, network, or monitoring deployment.

`python3 verify.py` rehearses the complete saved-input workflow. The six-slot case is original synthetic metadata. The 62-slot case uses original public approved USGS hydrology rows with deliberately withheld records and a synthetic retention floor. This is evidence format and failure-path qualification, not real security telemetry or production validation. See PROVENANCE.txt.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY
