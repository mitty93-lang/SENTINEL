# SENTINEL TLS Certificate Evidence Auditor v0.1.0

## About

This utility tells infrastructure and security teams whether the TLS server certificates they exported match the expected service identities, chain to the team's approved trust roots, and need renewal. Use it to check a certificate batch before a rollout, audit an internal trust migration, or hand a renewal list to service owners. It belongs to certificate assurance and PKI operations. Publishing the source makes the trust rules and output reproducible: reviewers can rerun the same local evidence without sending certificates or internal service lists to a hosted scanner.

The ZIP includes runnable Python source, dependency requirements, test fixtures, and a checksummed demonstration. It contains no private keys. It does not connect to hosts.

## Quick start

From the extracted ZIP, create and activate an isolated Python 3.11+ environment, then run:

```sh
python -m pip install -r requirements.txt
python tool.py example-manifest.json --at 2026-12-13T00:00:00Z
python -m unittest discover -q
```

The sample checks three service identities against a single test certificate chain. Two match and are due for renewal within 30 days; the deliberately incorrect name fails. The example root is for demonstration only. Use your own approved trust roots for real audits.

## Inputs and workflow

Create a manifest like `example-manifest.json`. Each service lists a unique `id`, a DNS identity in ASCII A-label format or an IP address, one `leaf` file, and optionally an `intermediates` file. Trust roots go in `trust_roots`. Use local relative paths within the manifest directory with certificate-only PEM bundles or single DER certificates. Wildcards belong in certificate SANs, not expected identities. All files are read without following symlinks; private-key PEM blocks are rejected.

Run with an explicit UTC verification time. `--renewal-days` controls the inclusive expiry horizon from zero to 730 days. Add `--format csv` for a service-owner queue or keep the default JSON for evidence retention. Output includes the service identity, expiry, result, hashes of supplied evidence, and the successful trust anchor fingerprint. `--require-current` returns 3 if any row fails validation or needs renewal, 2 for invalid input, and 0 for a completed run without a gate condition. Without the gate, a complete report exits 0 even when it contains failed checks.

The auditor uses cryptography's TLS server path and identity rules with the supplied CA roots and explicit time. It does not query revocation, Certificate Transparency, or live deployment state. Invalid input produces no partial report. For an unmatched row, verify the service's expected DNS/IP and the completeness of its intermediate bundle. A valid certificate export does not establish that the service is currently serving it.

Attribution: Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clue (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0. See [provenance](PROVENANCE.md) and [qualification results](TEST-RESULTS.txt).
