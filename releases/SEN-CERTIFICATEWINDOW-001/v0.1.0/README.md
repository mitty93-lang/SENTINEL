# CertificateWindow 0.1.0

Review actual local X.509 public certificate validity dates and DER SHA-256 against a chosen UTC date and full-day renewal threshold. One PEM block per entry; no private keys, URLs, trust validation, host testing, or certificate discovery. Output contains labels, dates and a hash, not subjects. Requires Python 3.10+ and the local [OpenSSL x509 utility](https://docs.openssl.org/master/man1/openssl-x509/). The sample certificate is a locally generated public-only fixture, not a trust anchor.

Run `python tool.py example.json`; exit 0 passes, 1 requests review, 2 rejects malformed input. The sample meets a 12-day renewal threshold exactly.

SEN-OF-14-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
