# AppControlEvidence 0.1.0

Classify saved, redacted Windows CodeIntegrity/Operational Event XML into App Control audit-only 3076 and enforced 3077 counts inside a stated half-open UTC interval. Other event IDs and out-of-window receipts are counted separately. Exact provider, channel, unique record ID and UTC time required. A caller-supplied count threshold evaluates the receipts, not policy effectiveness; absent events do not prove a device policy is disabled. See [Microsoft App Control event IDs](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/app-control-for-business/operations/event-id-explanations).

Run `python tool.py example.json` on Python 3.10+. Exit 0 meets declared evidence thresholds, 1 review, 2 unsupported input. No live channels, writes, device actions or raw path output.

SEN-OF-12-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
