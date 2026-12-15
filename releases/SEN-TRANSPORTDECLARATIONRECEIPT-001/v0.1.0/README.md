# TransportDeclarationReceipt v0.1.0

Compare saved Strict-Transport-Security header declarations with a supplied minimum duration and subdomain policy. Flags missing, repeated, malformed or policy-mismatched declarations without probing or identifying sites.

Run `python -I tool.py example.json` with Python 3.10+. Supply an opaque profile label and only the saved field values (without the field name), not hostnames, endpoint URLs, credentials or other headers. It checks the max-age and includeSubDomains directives within the documented simple directive-value subset; it does not claim browser state, deployment coverage, preload status or certificate behavior. The example's duration passes; max-age=0 does not. Exit 0 meets policy, 1 review, 2 invalid input.

[RFC 6797, HSTS](https://www.rfc-editor.org/info/rfc6797/). Catalogue SEN-OF-08-01, offline web assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
