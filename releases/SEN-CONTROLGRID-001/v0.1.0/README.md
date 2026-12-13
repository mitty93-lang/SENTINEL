# ControlGrid 0.1.0

**Show which required controls have current evidence across your system classes.** ControlGrid keeps evidence coverage separate from exemptions. A class without current evidence does not become covered just because a reviewer approved an exception. Use the output to reconcile a defensive audit's coverage and plan follow-up.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-17-01, Control coverage analysis.

## Run it

Python 3.10+, no extra packages:

```sh
python tool.py example.json > coverage.json
```

The included restore-check example has one covered pair and one exempt pair. Coverage stays one out of two. Advance the as-of date by one day to see the evidence expire and the exemption end.

## Bring your own evidence

Copy the example's exact JSON fields. Each required row names one system class and one control, with an inclusive maximum evidence age in calendar days (0–3,660). Evidence refers to a declared pair, a local evidence ID, a valid YYYY-MM-DD date and one outcome: `tested-pass`, `tested-fail` or `unconfirmed`. The newest as-of day governs; disagreement on that day remains conflicting. Future evidence does not contribute. Approved exemptions supplied separately have inclusive start and end dates and must reference a declared pair. Only one exemption per pair is supported. All evidence and exemption IDs must be distinct.

The report lists covered/required counts, dispositions, underlying evidence states, and input SHA-256. Exit 0 means every pair is covered or explicitly exempt. Exit 1 means a pair requires review; exit 2 means malformed input. An exemption never contributes to the covered count. Review the actual evidence, approval authority and authenticity separately. IDs are opaque lowercase ASCII tokens. Inputs are unchanged, and neither devices nor references are queried. Maximum 20,000 records per list and 8 MiB per packet.

Assessment context: [NIST SP 800-53A Rev. 5](https://csrc.nist.gov/Pubs/sp/800/53/a/r5/final).
