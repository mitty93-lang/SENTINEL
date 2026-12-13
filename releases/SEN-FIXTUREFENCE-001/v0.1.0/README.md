# FixtureFence 0.1.0

**Keep examples used to tune a defensive detector out of its holdout evaluation.** FixtureFence reads a saved metadata manifest for benign operational fixtures, such as backup heartbeat records. It flags shared source groups and exact content reused across splits. It also checks whether each required fixture family has enough distinct clean holdout groups.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL catalogue SEN-CY-19-02, Test corpus management.

```sh
python tool.py example.json > corpus-review.json
```

Use Python 3.10+, standard library only. The sample's tuning set has a distinct source from its two holdout sources. Copy a tuning digest into a holdout row to see how the duplicate contaminates the holdout count.

## Use your manifest

Use the exact sample fields. Each fixture has a unique opaque ID, a source-group ID shared by related records, a lowercase 64-digit SHA-256 digest of the original stable fixture bytes, a required family and a split of `tuning` or `holdout`. Use stable collection or template IDs to assign groups before splitting; key order and file names alone should not define independent sources. The example digests represent fictional backup record strings. Do not add fixture contents, user data, or runnable rules. Limits: 50,000 fixture rows, 256 families, 8 MiB input.

The clean count excludes holdout groups associated with cross-split exact duplicates or shared groups. It also excludes distinct holdout groups containing the same exact content. The process does not recompute or verify fixture digests, find near duplicates, run detectors or inspect systems. Exit 0 means the declared metadata passes, 1 identifies findings, and 2 rejects invalid input. Reports contain fixture IDs but not source-group IDs or per-fixture digests. Treat outputs as internal evidence.

Method context: [scikit-learn GroupKFold documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html) on non-overlapping groups. FixtureFence checks predefined splits; it does not use scikit-learn or perform cross-validation.
