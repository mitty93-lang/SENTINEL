# OpenApiOperationContinuity v0.1.0

Compare saved OpenAPI 3.1 JSON revisions for stable operation identifiers. Flags re-identification, removal, movement and deprecation changes. New identifiers are reported separately. It reports operation IDs, not routes, sends no requests, and resolves no external references.

Run `python -I tool.py example.json` with Python 3.10+. Wrap two contracts in the sample shape. Supports explicitly named inline Paths operations only, not client compatibility in general, webhooks, callbacks or route semantics. The example passes; replacing listRecords with enumerateRecords flags an identifier change. Exit 0 no review, 1 review, 2 invalid.

[OpenAPI Specification 3.1](https://spec.openapis.org/oas/v3.1). Catalogue SEN-OF-08-02, API assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
