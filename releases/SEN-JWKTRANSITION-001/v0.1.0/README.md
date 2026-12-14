# JwkTransition 0.1.0

Review offline RSA public-key rotation declarations from two minimal JWK Sets. Compares unique public-key thumbprints and detects changes under retained key IDs. Uses canonical e/kty/n member hashing from [RFC 7638](https://www.rfc-editor.org/rfc/rfc7638.html). A sample produced from three locally generated public-only RSA keys is included. No private material, tokens, signatures, URLs, trust or runtime verification. Supports only minimal public RSA signing-key records with optional alg/use labels and explicit kid.

Run `python tool.py example.json` on Python 3.10+. 0 meets the declared transition policy, 1 reports review issues, 2 rejects unsupported input.

SEN-CY-10-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
