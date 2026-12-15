# CertificateNameReceipt v0.1.0

Compare already exported certificate DNS-name declarations with an exact, approved literal inventory. Detect missing and unexpected names and flag unexpected wildcard declarations without emitting actual names. ASCII case and one trailing DNS dot normalize for inventory comparison. Wildcards are never accepted as replacements for literals, and duplicate canonical entries are invalid.

Run `python -I tool.py example.json` with Python 3.10+. Supply the sample JSON shape with opaque identifiers and independently exported DNS declarations. This tool does not parse certificates, check hostname authorization or trust, handle private keys, or contact endpoints. In the sample a capitalized literal with a dot still matches; replacing a required literal with a wildcard flags one missing and one unapproved name. Exit 0 exact literal set, 1 review, 2 invalid.

Catalogue SEN-OF-14-02, protocol security assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
