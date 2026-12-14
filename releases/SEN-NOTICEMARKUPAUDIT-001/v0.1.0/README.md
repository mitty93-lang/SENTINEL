# NoticeMarkupAudit 0.1.0

Review static copies of privacy notices for an explicit document language, one nonempty title and uniquely addressable required section IDs. Supply expected labels and HTML strings in a local JSON envelope. It identifies missing and ambiguous anchors, never requests a URL, evaluates scripts, echoes document text or makes a legal or accessibility compliance judgment. This is a basic documentary check, not a full HTML validator or browser test.

Run `python tool.py example.json` (Python 3.10+). Exit 0 meets the declared minimum, 1 requires review, 2 rejects unsupported input.

SEN-OF-08-01; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
