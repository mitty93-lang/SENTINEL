# EvalScribe 0.1.0

**Find classification regressions that a single score hides.** EvalScribe compares two sets of saved model predictions on the same labeled examples. A candidate can improve on apples while getting worse on pears with no movement in its combined score. EvalScribe records both changes and checks the thresholds you set.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue: SEN-CY-15-02, Model evaluation records.

## Quick start

Python 3.10 or newer; nothing to install beyond Python. From the extracted package:

```sh
python tool.py example-baseline.json example-candidate.json policy.json > comparison.json
```

The included fruit-sorting example returns 1 because pear recall fell even though macro F1 stayed the same. The original inputs stay untouched. Standard output is JSON; developer credit and input errors go to standard error.

## Use your records

- Create one UTF-8 JSON record per model revision: exact fields `schema` (integer 1), `model` (revision ID), `holdout` (lowercase SHA-256 digest of your canonical labeled holdout artifact), and `rows` (arrays of `[sample_id, true_label, predicted_label]`). Use identifiers of 1–64 ASCII letters, digits, dots, underscore, colon, or hyphens, starting with a letter or digit.
- Both records must name the same holdout digest and contain exactly the same uniquely identified samples and truth labels; row order does not matter. The digest is a declaration from your evaluation pipeline. If you need provenance, verify that digest against the original labeled artifact separately. Predictions must use classes represented in the holdout.
- Set `max_macro_f1_drop_bp`, `max_class_recall_drop_bp`, and `min_class_support` in policy JSON. One basis point is 0.01 percentage points. Drops larger than the specified tolerance trigger review; equality passes. Minimum support is a floor per truth class.
- Use exit code 0 for policy pass, 1 for review findings, and 2 for invalid or incomparable inputs. Save stdout and the supplied raw-file digests with the review history.

Reports include support, correct and predicted counts, per-class recall/precision/F1, unweighted mean of per-class F1 scores, and the number of paired examples gained and lost. For a class with no predictions, precision is recorded as zero. Threshold checks use exact fractions; displayed decimals are rounded. A result is a comparison of the supplied evidence, not a production performance forecast or a significance test. Class IDs appear in output; sample IDs do not. Use pseudonymous sample IDs and never include original input text, account details, or model prompts.

Built for model QA, regression triage, and reproducible release review. Input bounds: 50,000 rows and 8 MiB per record, 256 classes, and 16 KiB policy. EvalScribe never loads or runs model weights and never connects to a service.

Metric definitions reference: [scikit-learn model evaluation guide](https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-and-f-measures). Implementation is independent and uses the Python standard library.
