# SENTINEL Android Manifest Permission Gate v0.1.0

Check a local merged Android manifest against an SDK-specific allowlist and required permission set. The gate reports active and inactive declarations, unexpected active permissions, and missing required permissions. It reads expanded XML rather than APK or binary AXML and does not install or run apps.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py AndroidManifest.xml policy.json` with Python 3.10+. The policy gives an Android API level, allowed permissions, and required permissions. The gate evaluates [uses-permission](https://developer.android.com/guide/topics/manifest/uses-permission-element) and [uses-permission-sdk-23](https://developer.android.com/guide/topics/manifest/uses-permission-sdk-23-element) declarations, including maxSdkVersion. A permission is active if any declaration applies at the selected API level. This checks declarations, not runtime grants. Exit 0 is a policy match, 1 signals a policy mismatch, and 2 signals invalid input. JSON goes to stdout.
