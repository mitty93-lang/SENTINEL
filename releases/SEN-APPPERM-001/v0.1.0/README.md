# GrantWeave v0.1.0

GrantWeave compares permissions declared by two releases of the same Android app. It shows permissions added or removed and which Android API levels each change affects. Mobile app owners can review unexpected permissions before shipping an update and add the check to CI. Public source lets reviewers verify how Android permission declarations are interpreted and adapt the release gate to their own process.

## Quick start

Download and extract the release ZIP. Run with Python 3.10+ on Windows, macOS or Linux; no packages or account are needed.

```sh
python tool.py example-old.xml example-new.xml --max-api 36 --fail-on-unapproved
```

The JSON shows `android.permission.CAMERA` newly requested on API levels 33–36. The command exits 1 because the expansion has not been approved. Use `--allow android.permission.CAMERA` only after reviewing the expansion. Each approval applies to the selected API window. Exit 0 means a report was produced without triggering the gate. Exit 2 means an input or argument could not be processed.

Use final, merged, UTF-8 text `AndroidManifest.xml` files for the variants being compared. The tool reads standard and API-23-scoped permission requests and applies numeric `minSdkVersion` and optional permission `maxSdkVersion`. Output uses inclusive API intervals, with 2147483647 representing an open upper endpoint unless an explicit window is set. Same-name duplicates are combined. Approval results apply to declared requests, not device runtime grants. The tool does not install apps or inspect devices.

The ZIP ships source, sample manifests, tests and the checksum manifest. Run `python -m unittest -v` to reproduce the tests and `python package.py` to rebuild the ZIP in the parent directory. Read LICENSE for reuse and attribution terms.

**Creator:** Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.  
**Assistant engineering:** Clueweld.  
**Catalogue:** SEN-CY-13-02 Permission review.
