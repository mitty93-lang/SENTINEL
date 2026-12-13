# SENTINEL Review Capacity Planner v0.1.0

Choose defensive review tasks under a fixed analyst-minute budget. The planner reserves required tasks, then finds the optional subset with the largest total supplied benefit. It returns a portable JSON portfolio, unused minutes, excluded tasks and the input digest. It makes no calendar entries or assignments.

```sh
python tool.py example-budget.json > review-plan.json
python -m unittest -q
```

Each task has an opaque ID, positive integer minutes, nonnegative integer benefit, and boolean required flag. Treat benefit as your relative score, not inferred risk. Among equal-benefit solutions the tool prefers fewer minutes; equal-minute transitions preserve the first solution found in sorted task-ID order. If required minutes exceed capacity, the tool returns the shortfall without proposing a partial portfolio. It treats each task as indivisible, independent, and selectable once. It does not model staff skills, dependencies or time slots.

Python 3.10+ standard library. Up to 512 tasks, 10,080 total minutes and one 512 KiB input. Capability SEN-CY-20-04. [Design provenance](PROVENANCE.md) · [Tests](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
