# HeaderReceipt 0.1.0

**Check recorded HTTP response headers without contacting a site.** HeaderReceipt checks a saved sample against your approved settings for Strict-Transport-Security, nosniff, Referrer-Policy and optional no-store. It shows which approved profile lacks successful HTTPS evidence instead of treating missing samples as passing.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-08-01, HTTP security configuration review.

```sh
python tool.py example.json > header-review.json
```

Use Python 3.10+ and the exact sample JSON fields. Every approved profile lists its HSTS age floor, optional subdomain requirement, permitted referrer options, and whether it requires no-store. A capture records an opaque ID, profile, scheme, numeric status, and pairs for just the four named headers. Preserve repeated lines when exporting. Only successful HTTPS responses qualify as profile evidence. Supported HSTS syntax is unquoted decimal seconds; cache directives use plain tokens. Duplicate HSTS, nosniff or referrer lines require review. Choose policy requirements appropriate to the service rather than copying the sample to a deployment.

Exit 0 means the recorded headers match; 1 gives review findings; 2 means the input was invalid. Output includes input SHA-256 but no header values. The tool rejects URLs, cookies, authorization headers, and bodies by using a restricted input shape. It does not establish whether transport or headers are configured as declared on unseen routes, check certificate validity or follow redirects. Limits: 1,000 profiles, 10,000 captures and 8 MiB.

Reference: [OWASP Secure Headers Project](https://owasp.org/www-project-secure-headers/).
