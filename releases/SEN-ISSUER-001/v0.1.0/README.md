# IssuerPin v0.1.0

## About

IssuerPin checks a saved OpenID Provider discovery document against a policy you approve. Identity administrators can use it to review an export before an integration or compare an updated provider configuration with the approved issuer, endpoint hosts, signing algorithms and proof-key settings. It produces a machine-readable result without connecting to a provider.

**SEN-CY-10-03: Authentication configuration review**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10 or later. From the extracted ZIP:

```sh
python tool.py example-metadata.json example-policy.json
```

The example passes. Exit 0 means the checked fields match the supplied policy, 1 means policy findings, and 2 means malformed input or a missing file. The JSON output identifies affected fields and includes SHA-256 for both input files. It does not echo issuers, endpoint hosts, algorithm names or arbitrary metadata content.

## What the gate checks

- An exact issuer string, plus authorization, token and JWKS endpoints. The gate also checks userinfo, end-session, revocation and introspection endpoints when the metadata supplies them.
- Endpoints use HTTPS with no user credentials, query string, fragment or nonstandard port. Host matching uses the literal operator-approved host list, not suffixes or wildcards. These requirements intentionally define the local profile; the tool is not a universal OpenID conformance checker.
- The provider advertises standalone authorization-code response type and, when explicitly supplied, the authorization-code grant. Valid subject types are public or pairwise.
- Advertised ID-token signing algorithms must appear in your approved list. Unsigned tokens are excluded. The optional PKCE requirement checks for S256 in advertised methods.

Use one saved provider document and a separately trusted policy, each at most 1 MiB. The export declares server capabilities; it does not show what a live server enforces. IssuerPin does not fetch any URL, read tokens or validate live authentication. Public references: [OpenID Connect Discovery](https://openid.net/specs/openid-connect-discovery-1_0.html) and [RFC 8414](https://www.rfc-editor.org/rfc/rfc8414.html). Run `python -m unittest -q` to repeat qualification. Licence and provenance are included.
