# ClockTally v0.1.0

## About

ClockTally compares a saved Chrony configuration with your approved source policy. IT and security teams can use it to check time-client settings before a rollout or during an evidence review. It identifies unapproved source declarations, missing Network Time Security settings, and configurations that rely on files outside the supplied export. It does not resolve names, connect to servers or start Chrony.

**SEN-CY-09-01: Network configuration assessment**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10 or newer. Run this from the extracted ZIP:

```sh
python tool.py example.conf policy.json
```

The fictional example passes a policy requiring two approved source declarations, NTS, and client-only settings. Output is JSON with line numbers and typed findings, source counts, and hashes. It omits source addresses and filenames. Exit 0 means the audited declarations match the policy, 1 means findings, and 2 means malformed or unsupported tracked input.

## Scope

Supply a standalone UTF-8 Chrony configuration and a trusted JSON policy. The exact policy keys are `allowed_sources`, `minimum_sources`, `require_nts`, and `client_only`. Approved source entries have a `mode` of `server` or `pool` and an IP address or DNS name. DNS names are case-insensitive and may end in a dot. Each distinct qualifying declaration counts once; a pool declaration counts as one entry, regardless of the number of machines behind it. This is a count of configuration entries, not operational resilience or successful synchronization.

The gate reviews those source directives and flags `peer`, `refclock`, `include`, `confdir` and `sourcedir` beyond this standalone profile. It does not assume that included files are empty or try to open them. Client-only rules require a single explicit local `port 0` and no `allow` declaration. If your policy needs included files, assemble and review a sanitized standalone export rather than setting this gate against a partial one. Other directives are outside this review, and unsupported options on tracked source lines are rejected instead of guessed. Files are limited to 256 KiB each.

[Chrony configuration reference](https://chrony-project.org/doc/4.7/chrony.conf.html). Run `python -m unittest -q` for the bundled CLI and regression tests. Licence and provenance are included.
