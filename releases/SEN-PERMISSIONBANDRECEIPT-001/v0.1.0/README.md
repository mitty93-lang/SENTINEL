# PermissionBandReceipt v0.1.0

Compare expected Android manifest permission declaration bands against saved expanded XML, counting permission/API pairs outside or missing from policy. It does not query a device, infer runtime grants, send intents or inspect an APK.

Run `python -I tool.py example.json` with Python 3.10+. Supply an already merged manifest XML string, a bounded audit band and the expected exact permissions/bands per component. Supports literal top-level uses-permission and uses-permission-sdk-23 with an optional numeric maxSdkVersion. The example allows camera declaration at API 23–24; changing the manifest maximum to 25 adds exactly one unexpected permission/API pair. Exit 0 exact declaration parity, 1 review, 2 unsupported input.

[Android manifest overview](https://developer.android.com/guide/topics/manifest/manifest-intro). Catalogue SEN-OF-13-01, Android assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
