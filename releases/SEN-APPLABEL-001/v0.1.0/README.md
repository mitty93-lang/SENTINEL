# AppLabelCheck 0.1.0

**Catch mismatches between a mobile app’s reviewed data inventory and its store label before publishing an update.** AppLabelCheck compares normalized Google Play Data safety evidence against a local label draft, highlights unsupported or missing entries, and keeps unresolved team decisions visible. It works with saved administrative metadata, including records for third-party SDKs.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-13-04, Mobile assurance evidence.

## Run it

Python 3.10 or newer, standard library only:

```sh
python tool.py example.json > label-review.json
```

The sample lists location collection correctly but keeps a diagnostics-sharing decision open. Set `disposition` to `except` in a copy of the sample for an already approved exception. If the team decides to disclose it instead, add the exact type/action/purpose to the label draft.

## Use your own records

Use the exact JSON shape in the sample. The inventory and label must name the same release. Mark inventory `complete` true only when your reviewer considers the release inventory ready; false always returns a review finding. Each row uses a consistent internal mapping of data type, action (`collect` or `share`), and purpose. The inventory also needs an opaque source ID, an opaque review receipt ID and a reviewer decision (`disclose`, `except`, or `review`). If just one source declares a combination as disclosable, the label needs that combination. Exceptions never cancel a separate disclose decision. Do not enter user data, source content or network addresses. IDs are lowercase ASCII tokens of 1–64 letters, digits, underscores or hyphens. Maximum 20,000 rows per list and 8 MiB input.

Exit 0 means the supplied inventory decisions and label match; 1 returns findings; 2 rejects invalid input. The report includes local receipt IDs and input SHA-256, but not source IDs or raw data. Open your actual policy and evidence before making legal or store policy decisions. The tool neither interprets Google’s detailed exemptions, certifies coverage, inspects the app nor changes a store listing.

Reference: [Google Play Data safety guidance](https://support.google.com/googleplay/android-developer/answer/10787469?hl=en).
