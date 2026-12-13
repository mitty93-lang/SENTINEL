# ContractReceipt OpenAPI Response Review 0.1.0

ContractReceipt helps API documentation maintainers check that selected OpenAPI operations declare the exact documented method, response status, media type, nonempty response description and an optional schema. It compares a local JSON specification with an independent lightweight policy and flags missing entries. Matching a default response or wildcard media type does not count as exact documentation.

```sh
python -B tool.py example-api.json example-policy.json > contract-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all selected checks passed, 1 means some documentation needs review, and 2 means invalid inputs. Output contains operation IDs and input digests, never URL paths or endpoints.

Use JSON OpenAPI 3.0.x or 3.1.x, up to 8 MiB and 25,000 path keys, plus a policy JSON object with integer schema 1 and checks. Each of up to 20,000 unique checks contains operation_id, lowercase method, three-digit string status, lowercase media or null, and boolean require_schema. When requiring a schema, specify media. Direct response and schema component pointers are followed locally, up to 64 references per check. Missing, cyclic and unsupported references are reported; external URLs are never fetched. Only declared operations with matching explicit IDs are checked. This is a documentation presence check; it does not validate a full schema, send requests, test runtime behavior or inspect authentication.

Reference: [OpenAPI Specification 3.1](https://spec.openapis.org/oas/v3.1.html). Catalogue: SEN-CY-08-02 OpenAPI assessment. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
