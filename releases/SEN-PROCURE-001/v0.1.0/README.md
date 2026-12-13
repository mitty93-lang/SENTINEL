# LotTally 0.1.0

**Check approval evidence against the full value of a security purchase.** Two individually small purchase lots can cross a review threshold together. LotTally groups the purchase lots you supply by their request ID, checks combined amounts against approval ceilings, and identifies missing independent approval before the first recorded commitment.

Creator: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL **SEN-CY-24-03 Procurement oversight**.

## Quick start

Python 3.10 or newer, standard library only.

```sh
python tool.py example.json > findings.json
```

The sample combines $600 and $400 for one request. At the example $1,000 threshold a budget approver and a different oversight approver are required. Both were recorded before the first commitment for the combined amount, so the sample passes. For a review example, lower the oversight approval ceiling in a copy of the packet.

## Connect your records

Export UTF-8 JSON with the same exact keys as `example.json`. Supply stabilized lower-case IDs for requesters, approvers, requests and evidence records. Additional keys are rejected to keep descriptions, account details and credentials out of the input. Use one uppercase three-character currency code in each report; use positive integer minor units (cents for USD) throughout. An organization's threshold is inclusive and is the only escalation level in this version.

A request marked for review has no lots, no eligible budget approval, missing oversight at/above the threshold, or only a single identity for both roles. An approval must name the same request and currency, cover its full supplied value, and predate the first supplied commitment. Simultaneous timestamps do not demonstrate approval preceded commitment. Requesters cannot approve their own requests. Selected and excluded approval IDs and specific reasons appear in the report. Approver IDs do not appear in output. Exit codes: 0 all supplied groups pass, 1 review, 2 malformed or inconsistent input.

Use with purchasing records for security audits, software or services to prepare an oversight review. The tool does not determine whether lot splits are deliberate, discover related purchases under different IDs, validate identity or authority claims, or contact vendors. Confirm source export completeness and authorized approver roles before relying on it. Budget/oversight roles, timestamps and amounts refer to recorded evidence only. Reports preserve the exact packet's SHA-256 and leave sources unchanged. Input cap: 8 MiB, with up to 50,000 rows per array.

Method reference: [OECD Recommendation on Public Procurement](https://legalinstruments.oecd.org/en/instruments/OECD-LEGAL-0411) for oversight, delegated approval responsibility and independent internal controls. This independent implementation applies a user-configured test and makes no legal compliance determination.
