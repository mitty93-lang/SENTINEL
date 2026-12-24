# RetestDesk 0.1.0

**Keep old passing records from closing work on a new control revision.** RetestDesk reconciles a follow-up plan with results your team already recorded. It checks whether the result refers to the revised control, whether it came after the change, and whether competing records disagree. It also marks overdue plans and late evidence.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Catalogue SEN-CY-22-03, Retest management.

## Try it

Python 3.10 or newer, no runtime dependencies:

```sh
python tool.py example.json > retest-status.json
```

The included restore-drill example skips a pass on the old revision, accepts a pass recorded on the current revision, and marks it late. Use the result in routine defensive control reviews such as backup drills, evidence retention checks or policy follow-ups.

## Use your records

Copy the exact JSON fields in the example. A plan names the expected revision, when that control changed, and when evidence is due. Each result names a plan ID, the observed revision, assessment outcome and a local evidence ID. Use unique opaque IDs, 1–64 lowercase ASCII letters, digits, underscores or hyphens, beginning with a letter or digit. Supply all times as YYYY-MM-DDTHH:MM:SSZ and choose an explicit as-of time for repeatable reports. That time is inclusive; the change time itself is excluded because it does not establish before/after ordering. Due time is inclusive for on-time evidence.

The latest eligible observation governs. Different outcomes at the same latest second produce a conflict; agreeing records are all retained. A “verified record” means the packet reports an eligible passing result. RetestDesk does not fetch evidence references, verify signatures, rerun tests or update a system. Source records remain unchanged. The result includes the input SHA-256. Exit 0 means all plans have eligible passing records (possibly late), 1 means further review, and 2 means input rejected. The packet supports 50,000 plans and results per list subject to an 8 MiB cap.

Domain reference: [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/Pubs/sp/800/53/a/r5/final). RetestDesk applies the documented record workflow, not a compliance certification.
