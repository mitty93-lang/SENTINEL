# EvidenceQuorum Local Revision Check v0.1.0

## About

EvidenceQuorum checks whether the evidence for an assessment has enough independent approvals on its current revision. It gives assurance leads a repeatable gate before handing off an assessment or closing a quality review. It reports review receipts that do not qualify because they are stale, early, from the author, or from someone outside the approved roster.

**SEN-CY-22-04: Quality review**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10 or newer. Run this from the extracted ZIP:

```sh
python tool.py example.json --require-ready
```

The included synthetic packet has one valid approval, one author review, and one approval for an older hash. It needs two current independent approvals, so the exit status is 1. Update your own packet with the correct receipts rather than editing old approvals. Without `--require-ready`, valid packets always return 0; invalid input returns 2 in either mode.

## Prepare a review packet

Use the example JSON schema: a named assessment and snapshot timestamp, an approved reviewer ID list, raw evidence metadata, and review receipts. Each evidence record has an opaque ID, author IDs, current SHA-256, time it became ready and a quorum of 1–10. Each receipt has the evidence and reviewer IDs, the reviewed SHA-256, approval or rejection, and a timestamp. Obtain artifact hashes from the workflow that stores the artifacts; EvidenceQuorum reads only the packet, not its underlying files. Use whole-second timestamps with an explicit offset.

Reviewer IDs are case-insensitive in the gate. A person cannot approve their own item or approve a version before it was ready. Each reviewer can submit one receipt per evidence version; resolve duplicate receipts in the source workflow before export. Every evidence item must reach its approval quorum, and a current eligible rejection blocks its gate. The output includes a fingerprint of the input packet. The tool checks supplied identity and timing metadata, not human identity, cryptographic signatures or artifact custody. Keep the review roster and packet under your own trusted controls.

Run `python -m unittest -q` to replay the evidence checks. No accounts, network calls or external dependencies. License and attribution are included.
## Verify the supplied evidence bytes

The optional `--file-map MAP.json` maps every normalized evidence ID to an ordinary file name adjacent to the map. The CLI hashes these supplied files and requires both eligible sign-off quorum and matching revisions when `--require-ready` is set. Missing and mismatched files block readiness, while malformed maps exit 2. Symlinks are treated as unavailable and file names cannot contain directory separators. Each mapped file is capped at 64 MiB. The JSON result records the mapping digest and per-artifact status without exposing paths.

With the packaged sample, create a file called `file-map.json` containing `{"recovery-summary":"example-evidence.txt"}`, then run `python tool.py example.json --file-map file-map.json`. The file matches and the original fixture still lacks enough independent approvals.

This upgrade derives from SENTINEL EvidenceQuorum v0.1.0 at e71ea63b3f633d7b2a192a3efc3a155b596af418. SHA-256 is specified by [NIST FIPS 180-4](https://www.nist.gov/publications/secure-hash-standard). Run `python -m unittest -v` for the offline regression suite.
