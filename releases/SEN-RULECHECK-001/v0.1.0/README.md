# RuleLoom v0.1.0 | SENTINEL

**About.** Detection teams can catch misspelled Sigma selection names, unmatched groups, malformed expressions and unsafe YAML structures before a rule reaches review. RuleLoom checks standalone defensive Sigma detections locally and emits a JSON result for every file. It fits detection-engineering validation (SEN-CY-19-01). Open source makes the accepted rule profile and validation behavior inspectable and reproducible.

**Quick start** (Python 3.10+, from this extracted release):
```sh
python -m pip install -r requirements.txt
python tool.py example-service.yaml
python -m unittest -q
```
The example returns one passed rule, three selections and an input SHA-256. Pass several YAML files to evaluate them in one invocation. Use `--strict-unused` to fail the command when a well-formed rule declares unused selections. Exit status 0 means every file passed, 1 means at least one failed, and 2 means invalid invocation or missing YAML dependency. Results omit detection values.

**Accepted profile.** One UTF-8 YAML document per file (256 KiB maximum). Log source and detection sections are required. Selection values may be field maps, alternatives as lists of maps, or text keywords. Conditions accept exact identifiers, parentheses, `and`, `or`, `not`, a numeric count or `all` followed by `of`, wildcard selections and `them`. Wildcards must resolve to existing selections. The tool checks syntax and references; it does not resolve field modifiers, run rules against logs, or guarantee query compatibility with a detection backend. Correlation, filters, aliases and multi-document rules do not belong to this profile.

Created by **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**.
