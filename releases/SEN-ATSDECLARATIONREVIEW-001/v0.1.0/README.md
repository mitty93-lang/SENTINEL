# AtsDeclarationReview 0.1.0

Review a local iOS Info.plist XML declaration for four App Transport Security opt-in relaxation flags and an explicit maximum number of exception-domain entries. Lists the flagged setting keys and exception count, never domain labels. Conservative declaration policy: any declared true flag requests review, irrespective of precedence, platform version, or app purpose. This does not evaluate runtime ATS, effective transport security, entitlement, or compliance. [Apple ATS documentation](https://developer.apple.com/documentation/bundleresources/information-property-list/nsapptransportsecurity).

Python 3.10+: `python tool.py example.json`; exit 0 passes, 1 review, 2 invalid. No endpoints, devices, requests or package execution.

SEN-OF-13-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
