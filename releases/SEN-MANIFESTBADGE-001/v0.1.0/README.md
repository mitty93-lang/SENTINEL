# ManifestBadge Android Release Review 0.1.0

ManifestBadge checks the explicitly declared application-level settings in an authorized merged Android release manifest against your release policy. It distinguishes missing attributes and nonliteral values from an exact boolean match. This helps release reviewers notice omissions and build-variant drift without touching devices or app packages.

```sh
python -B tool.py example-manifest.xml example-policy.json > manifest-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. The first file is UTF-8 text XML without a DTD, at most 8 MiB. The second is JSON with integer schema 1 and declarations mapping one or more of allowBackup, debuggable, testOnly or usesCleartextTraffic to literal JSON booleans. The program compares literal values in the Android namespace on one direct application element. Exit 0 means the selected declarations match, 1 means at least one needs review, and 2 means invalid input.

When present, the report notes backupAgent, dataExtractionRules, fullBackupContent or networkSecurityConfig by attribute name without reading its value or resolving referenced files. The report does not infer unspecified defaults, Android version-dependent behavior, whether networking libraries honor the platform configuration, or whether every backup or migration path is disabled.

[Android application manifest reference](https://developer.android.com/guide/topics/manifest/application-element). Catalogue: SEN-CY-13-01 Application manifest review. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
