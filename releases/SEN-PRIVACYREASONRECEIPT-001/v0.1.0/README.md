# PrivacyReasonReceipt 0.1.0

Compare an actual local Apple PrivacyInfo.xcprivacy XML plist with a maintainer's explicit API-category/reason policy. Highlights absent or undeclared categories and out-of-policy codes. Uses bounded plain XML and rejects unsupported declarations and duplicate keys. The policy is supplied by the user; this tool does not hard-code Apple's allowed reasons, interpret purposes, check App Store eligibility, inspect code, or access apps or devices. [Apple privacy manifest documentation](https://developer.apple.com/documentation/bundleresources/app-privacy-configuration/nsprivacyaccessedapitypes/nsprivacyaccessedapitypereasons).

Run `python tool.py example.json` with Python 3.10+. Exit 0 matches stated policy, 1 indicates review, 2 malformed input. No network or data collection.

SEN-OF-13-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
