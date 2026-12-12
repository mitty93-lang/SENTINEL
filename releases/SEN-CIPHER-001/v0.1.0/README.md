# SENTINEL HMAC Known-Answer Gate v0.1.0

Check an HMAC-SHA-2 profile by running known-answer tests against Python's standard-library HMAC. The gate accepts SHA-256, SHA-384 and SHA-512, requires a declared tag length of at least 16 bytes, and returns a failing exit status when a vector does not match. It does not print keys, messages, or calculated tags.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.json` with Python 3.10+. The example contains public test vector 1 from [RFC 4231](https://www.rfc-editor.org/rfc/rfc4231). Use only test keys in fixture files. A profile specifies algorithm and tag_bytes and each vector supplies id, key_hex, message_hex and expected_tag_hex. Shorter tags use the leftmost bytes. Exit 0 means all vectors matched; 1 is a mismatch; 2 is invalid input. This checks fixture interoperability with the local runtime, not the security or compliance of a production deployment.
