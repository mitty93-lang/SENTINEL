# TrustParcel 0.1.0

**Spot missing or out-of-date measured-boot evidence without restarting a computer.** TrustParcel compares summaries exported by your attestation process with a profile you approve for each machine. It flags old records, unapproved verifier names, reported Secure Boot mismatches, and missing or changed measurements, without printing measurement digests.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue SEN-CY-12-03, Hardware trust evidence review.

## Run the example

Requires Python 3.10+ and no additional packages.

```sh
python tool.py policy.json example.json > trust-review.json
```

The example matches the approved workstation profile. An approved alternate PCR value models a planned change. Adjust a copy of the measured value to see a review finding.

## Map your evidence

The policy has expected assets, approved profile IDs, trusted verifier IDs, a Secure Boot expectation, an age limit in seconds, and the SHA-256 PCR indices and digest allowlists per profile. A platform profile should be maintained by an authorized baseline owner for the exact device family and known-good boot configurations. Do not copy measurements from an unknown device into the approved baseline.

The batch has an explicit as-of UTC second and one summary per known asset. Keep fields and types identical to the examples; identifiers are opaque local aliases. Timestamps are YYYY-MM-DDTHH:MM:SSZ. An observation at the age limit is accepted; a future observation is not. The batch may have missing assets, which are reported separately. Maximum 2,000 assets, 128 profiles, 8 MiB per input; PCR indices 0–23 and up to 16 approved digests per index. Only SHA-256-bank entries and the indices listed in the profile are compared; additional observed indices are not certified. The report includes receipt IDs and the two input SHA-256 hashes.

Exit 0 means supplied evidence matches the defined profile; 1 means review findings; 2 means invalid input. TrustParcel consumes summaries from your independently trusted verifier. It does not validate TPM quote signatures, challenge freshness or nonce binding, replay event logs, inspect machines, or determine whether firmware is compromised. A matching summary is not attestation proof on its own.

Reference: [Microsoft's device health attestation overview](https://learn.microsoft.com/en-us/windows/security/operating-system-security/system-security/protect-high-value-assets-by-controlling-the-health-of-windows-10-based-devices).
