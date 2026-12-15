# AssetIntegrityReview 0.1.0

Check actual local asset bytes against one explicitly declared SHA-256, SHA-384 or SHA-512 Subresource Integrity token. Use an opaque label, padded canonical base64 payload and one token per asset. The included example is a benign stylesheet hashed independently with OpenSSL. This does not model multiple SRI alternatives, browser CORS, asset serving, publisher authorization or runtime behavior. See [W3C Subresource Integrity](https://www.w3.org/TR/sri/).

Python 3.10+: `python tool.py example.json`; exit 0 matches, 1 digest mismatch, 2 unsupported/malformed input. No network, execution, downloads or live sites.

SEN-OF-08-01; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
