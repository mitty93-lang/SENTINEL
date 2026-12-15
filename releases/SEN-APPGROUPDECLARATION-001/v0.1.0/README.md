# AppGroupDeclaration v0.1.0

Compare the declared iOS App Groups entitlement for each application component with an approved exact group set. Flags missing and unexpected declarations without emitting group identifiers. This does not check signed entitlements, provisioning, account registration, or device behavior.

Run `python -I tool.py example.json` with Python 3.10+. Supply a local JSON wrapper as shown, with XML entitlement documents and each component’s expected group labels. Supports literal iOS group identifiers beginning with group. and the standard Apple XML plist declaration. Unsupported templates, malformed XML, and duplicate top-level keys are rejected. The example passes; changing its declared group flags one missing and one unexpected group. Exit 0 exact agreement, 1 review, 2 invalid.

[Apple App Groups Entitlement](https://developer.apple.com/documentation/BundleResources/Entitlements/com.apple.security.application-groups). Catalogue SEN-OF-13-02, iOS assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
