# PulseSieve v0.1.0

## About

PulseSieve checks whether an exported telemetry feed produced heartbeat evidence at expected times. Security operations teams can use it during control validation, after a maintenance window, or before accepting an evidence export. It reports the exact intervals that lack evidence and separates repeated timestamps from late or out-of-window observations.

**SEN-CY-17-02: Telemetry evidence review**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

From the extracted ZIP, run this with Python 3.10 or later:

```sh
python tool.py example-plan.json example.csv --fail-on-gap
```

The inert sample records two of five expected slots, three missing slots in two intervals, one repeated timestamp, one observation outside tolerance, and one observation outside the window. An exit status of 1 is expected. Remove `--fail-on-gap` to produce the same report with exit 0. Exit 2 means invalid input and no report.

## Input, evidence, and scope

The JSON plan defines a UTC-normalizable start and exclusive end and a list of feeds. Each feed uses an opaque ID, whole-second cadence, and a nonnegative whole-second tolerance smaller than its cadence. The plan window must contain a whole number of slots for every feed. CSV uses the exact header `feed_id,observed_at`. Date-times must contain seconds and an explicit UTC offset. The tolerance includes its boundary. Reports identify missing expected timestamps as coalesced intervals, ending before the next timer slot.

Out-of-order observations are accepted. Repeated timestamps in the same feed count once for coverage; distinct observations within the same slot also earn at most one slot. Evidence after the per-slot tolerance does not fill that slot. Unknown feeds and malformed rows are rejected. Limits: 31 days, 100 feeds, 100,000 expected slots, 100,000 evidence rows, and 8 MiB of evidence.

An empty evidence interval shows what the export does not establish; it does not establish that a source was offline. The tool performs no capture, network checks, or automated action. Use opaque feed IDs rather than addresses. JSON includes exact SHA-256 values for both inputs and attribution on stderr. A heartbeat missing from the export is a prompt to verify the collection process. See [NIST SP 800-92](https://csrc.nist.gov/pubs/sp/800/92/final) for broader log-management context; running this tool does not establish conformance.

Run `python -m unittest -v` and `sha256sum -c SHA256SUMS` from the extracted ZIP. License and provenance are in the supplied files.
