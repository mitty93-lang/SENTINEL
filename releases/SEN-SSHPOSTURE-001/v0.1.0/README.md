# CipherLedger v0.1.0

## About

CipherLedger compares an OpenSSH client's effective algorithm settings with your approved policy. IT administrators and security reviewers can check a saved configuration before rollout and compare it with an earlier export to document what changed. The tool reads files locally. It does not connect to a host or modify settings. The source and hashes make a review repeatable without publishing account names or key paths.

**SEN-CY-14-04: Cryptographic configuration review**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Python 3.10+; no packages required. From the extracted ZIP:

```sh
python tool.py example-effective.txt approved.json
```

The example should return `"pass": true`. To reproduce the example settings from OpenSSH:

```sh
ssh -G -F example.config sentinel.invalid > effective.txt
python tool.py effective.txt approved.json
```

The supplied demonstration uses an isolated config with no Match/Include blocks. The evaluator consumes saved exports; it does not run `ssh` itself. Use the effective export for the approved client/host profile, not a raw configuration containing unevaluated rules.

## Policy and results

Choose the families to audit: `ciphers`, `macs`, `kexalgorithms`, `hostkeyalgorithms`, and `pubkeyacceptedalgorithms`. Each policy rule defines an exact `allow` list. Optional `require_any` groups require at least one named member. `preferred_first` checks the first configured choice. Use `--baseline earlier.txt` to report changes in membership or preference among the algorithms shared by both snapshots. Drift and policy findings are separate.

Reports include policy and input SHA-256, reviewed families and concrete findings. The gate returns 0 for compliant inputs, 1 for a policy finding and 2 for invalid input. The review describes exported client settings, not negotiated session results. The example is a test policy; use your organization's own approved algorithms.

Run `python -m unittest -v` and `sha256sum -c SHA256SUMS` to reproduce the checks. `package.py` rebuilds the ZIP adjacent to this directory. See [OpenSSH ssh(1)](https://man.openbsd.org/ssh#G) and [ssh_config(5)](https://man.openbsd.org/ssh_config#Ciphers). License and attribution are in LICENSE and NOTICE.
