# TopicSignal 0.1.0

**Choose where to improve security-awareness material without ranking individual learners.** TopicSignal analyzes anonymous correct, incorrect and skipped totals for one question per topic. It identifies topics clearly below the selected goal, where too many participants skipped a question, and where more responses are needed.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-16-01, Awareness assessment.

## Run the example

Python 3.10 or newer, no additional dependencies:

```sh
python tool.py example.json > topic-review.json
```

The example shows backup awareness above an 80% goal, contact reporting below it, and account recovery too close to call. Two other topics lack adequate response data.

Supply the exact fields in the example. Each topic ID represents one question and uses a lowercase opaque identifier. No question text, identifying learner data or individual responses are accepted. Use counts from a consistent scoring rule and one answer per eligible participant on each question. Set an answered-count floor (10–10,000), a maximum skipped percentage in basis points (0–10,000) and a goal in basis points (1–9,999). Skips are divided by the total answering or skipping that question; if the rate exceeds the maximum, its estimate is withheld. Estimates divide correct by answered and include a 95% Wilson interval. A topic is below goal when the whole interval lies below the goal, and above goal when its lower bound meets or exceeds it; overlap is uncertain.

This is an item-level diagnostic, not an estimate of course effectiveness, correct guesses or evidence of causation. Highly selective attendance, correlated answers or self-selection undermine the inference. Review small and overlapping exports for privacy before sharing: withheld raw counts do not guarantee anonymity. No prompts are administered. Exit 0 emits the report, 2 rejects invalid input. Output includes input SHA-256 and no raw counts. Up to 2,000 topics, 8 MiB input.

Method: [NIST Engineering Statistics Handbook, Wilson confidence intervals](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm).
