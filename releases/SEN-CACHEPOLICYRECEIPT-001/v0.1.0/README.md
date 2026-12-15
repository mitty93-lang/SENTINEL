# CachePolicyReceipt v0.1.0

Check saved HTTP response Cache-Control declarations for two explicit local policies: no storage, or no shared storage. For no storage, requires unqualified no-store; for no shared storage, accepts unqualified private or no-store. A private directive qualified with field names does not cover the whole response. The checklist flags conflicting shared caching declarations for review and does not claim to emulate an HTTP cache.

Run `python -I tool.py example.json` with Python 3.10+. Supply only saved field values and opaque profile labels, no URLs, bodies, cookies or authentication material. The sample passes; replacing no-store with no-cache does not meet the no-storage policy. Exit 0 documentary requirements met, 1 review, 2 invalid input. No browser, requests, or external network targets are used.

[RFC 9111 HTTP Caching](https://www.rfc-editor.org/rfc/rfc9111.html). Catalogue SEN-OF-08-01, offline web application assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
