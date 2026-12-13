# ReportTempo v0.1.0

## About

ReportTempo turns a security reporting queue export into a local triage report. Helpdesk leaders and awareness teams can compare channels, measure service levels, and see the age of the oldest untriaged report. Use the JSON output for audit records or CSV for a dashboard. Open source lets each team check exactly how the denominator and delay statistics are calculated.

**SEN-CY-16-04: Reporting metrics**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

From the extracted release folder, using Python 3.10+:

```sh
python tool.py example.csv --as-of 2026-12-13T14:00:00Z --sla-seconds 1800 --minimum-channel-size 2
```

The example has five reports, three triaged, and two open. One open report is past the 30-minute SLA. Two of four reports with known SLA outcomes met the target (50%). Add `--format csv` for tabular output.

## Input and metrics

Use a UTF-8 CSV with the exact header `id,channel,received_at,triaged_at`. Use unique opaque IDs, a channel label, and whole-second timestamps with explicit offsets. Leave the last column blank for untriaged reports. The snapshot includes only events as of the declared instant; rows with future, reversed, or duplicate records are rejected. No emails or message contents are needed.

The SLA threshold is inclusive. Open reports still within their target are tracked separately and do not count in the rate denominator. P90 uses nearest rank on triaged reports. The elapsed time is continuous clock time, not business hours. The tool includes all reports in the totals and omits channel rows below the configurable minimum (default five). Suppression is not anonymization: the aggregate and large channel rows may reveal residual counts. Report IDs are not emitted; the SHA-256 links the report to its source export. Maximum input: 8 MiB and 50,000 records.

Exit 0 means the report was produced, even if it shows SLA misses; exit 2 means invalid input. Run `python -m unittest -v`, `sha256sum -c SHA256SUMS`, and `python package.py` to check or rebuild the release. See LICENSE and NOTICE for attribution terms.
