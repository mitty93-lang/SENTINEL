# TrailPosturePacket v0.1.0

Join two separately captured, redacted CloudTrail documents: Trail configuration and logging status. Reports independently missing, stale, disabled, or unknown controls for multi-region status, log file validation configuration and observed logging. This checks declarations only, not delivered logs, digests, coverage events, or cloud accounts.

Run `python -I tool.py example.json` with Python 3.10+. Normalize saved receipts into the sample JSON shape with the same opaque trail label, ISO observation dates and Boolean or null states. Use a common organizational reporting date. The sample allows seven calendar days and passes; changing status to November 1 produces a stale receipt even if logging said true. Exit 0 all evidence current and enabled; 1 review; 2 invalid.

[AWS Trail API](https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_Trail.html) and [AWS GetTrailStatus API](https://docs.aws.amazon.com/awscloudtrail/latest/APIReference/API_GetTrailStatus.html). Catalogue SEN-OF-11-01, cloud security assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
