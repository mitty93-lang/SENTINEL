# ContractAuthReview 0.1.0

Compare a local OpenAPI 3.1 JSON Paths document with an explicit policy listing operation IDs and whether anonymous access is allowed. Checks inherited security and operation overrides, including anonymous alternatives. Reports only operation labels. It does not validate full OpenAPI, callbacks or webhooks, does not verify authorization at runtime and never resolves references or calls APIs. See the [OpenAPI specification](https://spec.openapis.org/oas/v3.1.0.html).

Run `python tool.py example.json` (Python 3.10+). Exit 0 means the declaration meets the stated policy, 1 means review, 2 means unsupported input. It accepts no credentials and needs no network.

SEN-OF-08-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
