# ChunkDigestReceipt v0.1.0

Check expected SHA-256, SHA-384 or SHA-512 digests against declared byte chunks, without substituting decoded text or changing chunk boundaries. It also checks that the local streaming and whole-buffer computations agree. Useful while preparing portable test-vector handoffs.

Run `python -I tool.py example.json` with Python 3.10+. Supply lowercase hex bytes, allow an empty chunk, and supply an independently sourced expected digest in lowercase hex. The fixture checks SHA-256 of ASCII abc split across two nonempty chunks with an empty update, and SHA-512 of the empty message. Changing byte 61 to 62 produces a mismatch. Exit 0 all match, 1 mismatch, 2 malformed input. The same standard library supplies both calculations; this is a consistency check, not independent validation of the hash implementation, signing, or authentication.

[NIST Secure Hash Standard, FIPS 180-4](https://csrc.nist.gov/pubs/fips/180-4/upd1/final). Catalogue SEN-OF-14-01, cryptographic implementation review extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
