# SENTINEL Training Outcome Chart v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Development assistance: Clueweld (ChatGPT). Release SEN-LEARN-001; market capability SEN-CY-16-02, Training effectiveness.

Create a portable SVG showing how pass rates changed across matched pre/post training cohorts. Use the JSON output for a machine-readable summary. Unlike the tabletop runner, this tool does not administer questions or score individual exercises.

```sh
python tool.py example-cohorts.json > outcomes.svg
python tool.py example-cohorts.json --format json --minimum-matched 15
python -m unittest -v
python package.py
```

[Open the example chart](example-outcomes.svg). In the fictional recovery cohort, 10 of 20 matched learners passed before training and 15 of 20 after: 50.0% to 75.0%, a gain of 25.0 percentage points. The four-person pilot is suppressed.

The input is a JSON object with `cohorts`. Each row supplies a non-identifying `cohort` label and four transition counts: `fail_fail`, `fail_pass`, `pass_fail`, `pass_pass`. Include only matched records from the same pre/post cohort and use the same scoring standard. Unmatched participants are excluded before aggregation; missing matches and causal effects are not estimated. Thresholds can hide small cohort counts, but do not guarantee anonymity across repeated or overlapping reports. Avoid names in cohort labels.

Python 3.10+, standard library. UTF-8 JSON up to 256 KiB, 50 cohorts, one million per transition cell. The default suppression threshold is 10 matched outcomes. Exit 0 generates the artifact; exit 2 rejects invalid input. Attribution goes to stderr.

[Provenance](PROVENANCE.md) · [License](LICENSE) · [Test evidence](TEST-RESULTS.txt)
