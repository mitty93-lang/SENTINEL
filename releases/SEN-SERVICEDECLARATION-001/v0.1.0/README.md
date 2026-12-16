# Service Declaration Recheck — private
Offline defensive review of a saved systemd Service fragment. Run python3 unitreview.py --help. Compare byte-pinned before/after copies for explicit NoNewPrivileges, PrivateTmp, ProtectSystem and ProtectHome declarations. Do not treat this review as loaded policy: unit composition, scope applicability, overrides, variables and service-version semantics are not evaluated. Hold missing or unresolved controls separately from malformed evidence. No live service commands, system changes, or inferred service protection. Fixtures in verify.py are original and never installed.
Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://www.synthicsoftlabs.com/

Standalone declaration review only; never treats a saved fragment as effective runtime policy. Compare false, missing, unresolved and corrected declarations without service execution. A reproducible acceptance fixture uses a separately retrieved pinned public stock systemd service declaration. See the verification instructions below.

Qualification source: https://raw.githubusercontent.com/systemd/systemd/v255/units/systemd-timedated.service.in . Run python3 verify_source.py LOCAL_UNIT SOURCE.txt. Source bytes are not redistributed; an unrendered build marker is intentionally held, and the clean derived fixture removes that marker explicitly before testing declarative policy.
