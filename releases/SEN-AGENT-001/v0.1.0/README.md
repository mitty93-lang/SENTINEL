# SENTINEL Sandbox Tool-Policy Trace Validator v0.1.0

SEN-AGENT-001: Compare recorded sandbox tool-policy test cases against a declared policy. Check unexpected decisions or execution and identify policy capabilities that have no test record. It reads local normalized JSON, never sends prompts, invokes a model or runs a capability, and records no prompt text or tool payloads.

```
python tool.py policy.json trace.json
python -m unittest -v
```

Python 3.10+, standard library. The policy maps capability IDs to `always`, `approval`, or `deny`; unlisted capabilities default to deny. A trace record supplies a unique case ID, capability ID, recorded approval, decision and observed execution flag. A reported approval is evidence supplied by the caller, not a validated approval receipt. Exit 0 means no violated test case, exit 1 reports policy mismatches or unexpected execution, and exit 2 rejects invalid input. The included cases use fictional formatting, reporting and theme capabilities.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
