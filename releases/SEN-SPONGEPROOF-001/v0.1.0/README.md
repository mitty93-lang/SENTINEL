# SpongeProof SHA-3 Runtime KAT 0.1.0

SpongeProof is an offline known-answer check for software teams that use Python's SHA-3 or SHAKE runtime. It compares the running implementation against frozen public or externally generated answers. It checks all six FIPS 202 algorithms, one-shot and four chunk sizes, and whether extended SHAKE output has the expected prefix. It reports the exact vector file digest and marks any algorithm without a supplied vector as unrepresented.

```sh
python -B tool.py > sha3-results.json
python -B tool.py path/to/public-vectors.json
python -B -m unittest discover -v
```

Python 3.10+ standard library; no external dependency for execution. Exit 0 means all supplied vectors matched, 1 means one or more comparisons mismatched, and 2 means malformed input or an unavailable runtime. The bundled suite covers every supported algorithm. Provide only public non-sensitive vectors. The CLI reads a JSON file up to 8 MiB with integer schema 1 and a vectors array of 1–512 rows. Each row has id, algorithm, input_hex, output_bytes, and expected_hex. Hex must be lowercase and byte-aligned; messages may be empty and up to 65,536 bytes. Fixed hash values use their specified output length; SHAKE accepts 1–4,096 bytes. Vector IDs must be unique.

Frozen fixtures derive from the [FIPS 202 family](https://csrc.nist.gov/pubs/fips/202/final) and an OpenSSL reference run, with public known values checked as recorded in PROVENANCE.md. This is a runtime regression check, not algorithm certification, validated-module status, provider identification, or an assessment of an application's use of hashes.

SENTINEL catalogue: SEN-CY-14-02 Known-answer testing. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
