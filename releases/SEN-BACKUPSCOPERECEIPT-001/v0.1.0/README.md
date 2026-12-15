# BackupScopeReceipt v0.1.0

Verify that selected Android app paths are explicitly excluded from cloud backups and direct device transfers in supplied Android 12+ extraction-rules XML. The report counts missing exclusions per channel without echoing paths.

Run `python -I tool.py example.json` with Python 3.10+. Supply the same JSON shape with each app's path policy and copied XML as a JSON string. A same-domain parent exclusion covers child paths; similarly spelled siblings do not match. The fixture protects one path through a parent folder in cloud backup and an exact file in device transfer.

Exit 0: all paths explicitly excluded in both channels; 1: missing explicit exclusion; 2: invalid input. It does not infer exclusion from allowlist semantics or assess manifest bindings, legacy backup, or cross-platform transfer. It takes no device or app actions. Supports canonical ASCII relative path components, plus `.` for an entire domain.

[Android Developers: Auto Backup](https://developer.android.com/identity/data/autobackup). Catalogue SEN-OF-13-01, Android assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
