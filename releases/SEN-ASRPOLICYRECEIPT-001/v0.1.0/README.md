# AsrPolicyReceipt 0.1.0

Compare a local JSON export of just the two Defender AttackSurfaceReductionRules preference arrays with expected per-rule actions. Reports labeled differences and untracked count; preserves distinct disabled, block, audit and warn states. The sample uses a fictional GUID. Policy comes from the caller, not an automatic hardening prescription; observed preferences do not establish effective runtime enforcement. See [Microsoft ASR configuration](https://learn.microsoft.com/en-us/defender-endpoint/attack-surface-reduction-rules-configure).

Run `python tool.py example.json` with Python 3.10+. Exit 0 matches, 1 review, 2 malformed/unsupported. No Windows calls, policy changes, or endpoint testing.

SEN-OF-12-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
