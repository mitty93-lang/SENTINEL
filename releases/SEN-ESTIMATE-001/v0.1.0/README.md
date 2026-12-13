# SurveyCost v0.1.0

## About

SurveyCost turns staffing estimates, supplied hourly rates and fixed costs into low, base and high budgets for a defensive assessment. Security teams and procurement reviewers can compare assumptions and catch a base estimate above an internal budget before approving work. It is a local calculator, not a scheduling, vendor-selection or purchasing tool.

**SEN-CY-20-01: Assessment cost modeling**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10 or newer; no dependencies outside the standard library. From the extracted ZIP:

```sh
python tool.py example.json --fail-base-over-budget
```

The fictional example calculates USD 358.05 low, 653.13 base and 1,058.20 high. The base estimate is 146.87 below the supplied budget. JSON includes per-line costs, subtotals, contingency, budget variance and the plan fingerprint.

## Prepare a plan

Supply one three-letter currency identifier, a contingency percentage 0 through 100, an optional budget, rates, labor activities, and fixed lines. Operational inputs are decimal strings with at most two fractional places. Each line has an opaque ID and each low/base/high triplet must be nondecreasing. Labor lines refer to a supplied hourly rate. Enter fixed amounts directly; use three identical amounts if there is no uncertainty. Do not enter different currencies in one file. The program does not perform currency conversion.

Each labor line is rounded independently to two decimals with ties rounded away from zero. Contingency is calculated on the sum of rounded labor lines and fixed amounts then rounded once. Budget delta is budget minus total. Without the optional base-budget gate, valid calculations exit 0. With the gate, an over-budget base estimate returns 1; malformed inputs or a missing budget return 2. Any taxes or fees you want included must be expressed by your own fixed lines. The model contains no provider pricing or financial recommendations.

Run `python -m unittest -v` for qualification. See [Python decimal documentation](https://docs.python.org/3/library/decimal.html) for rounding behavior. Source attribution and license are included.
