# AndroidReleaseContract 0.1.0

Review decoded merged Android manifest XML against local package, increasing versionCode, minimum SDK, target SDK, and release-only flags. Requires explicit literal decimal SDK and version values; resource aliases and preview codenames are unsupported. This is authoring evidence, not proof of APK signing, runtime policy, Play eligibility, or installed behavior. See the [Android manifest docs](https://developer.android.com/guide/topics/manifest/manifest-intro).

Run `python tool.py example.json` with Python 3.10+. Exit 0 means the contract passed, 1 requires review, 2 rejects unsupported input. No APKs, devices, requests or credentials.

SEN-OF-13-01; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
