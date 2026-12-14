# AttestationSubjectCoverage 0.1.0

Check whether saved in-toto Statement v1 records include the required predicate types for each declared artifact name and SHA-256 digest. Distinguishes absent coverage from conflicting digest evidence, even if another record matches. The sample uses the computed SHA-256 of ordinary release documentation. It does not establish signer identity, verify signatures, interpret predicate claims, or authenticate the artifact you originally hashed. See [in-toto Statement v1](https://github.com/in-toto/attestation/blob/main/spec/v1/statement.md).

Run `python tool.py example.json` on Python 3.10+. Exit 0 meets declared coverage, 1 identifies review items, 2 rejects unsupported input. No binary reading, URLs fetched, or network.

SEN-OF-07-01; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
