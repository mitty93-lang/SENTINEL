# SENTINEL OpenAPI Access Policy Gate v0.1.0

Compare the effective authentication declared by a local OpenAPI 3.0 JSON export against expected public and protected operations. The gate checks policy coverage, root security inheritance, operation overrides, optional anonymous alternatives, and declared scheme references. It sends no API requests.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.json policy.json` with Python 3.10+. In the policy JSON, use uppercase method plus path as the key and public or required as the value. Coverage defaults to required for every operation. Supply a locally bundled, JSON-formatted OpenAPI document with inline path items and security scheme definitions. The checks implement the [OpenAPI 3.0.3 security requirement semantics](https://spec.openapis.org/oas/v3.0.3.html). They do not replace full OpenAPI schema validation or verify authorization at runtime.

JSON output goes to stdout. Exit 0 is a match, 1 signals policy mismatches or missing fixture coverage, and 2 signals invalid or unsupported input.
