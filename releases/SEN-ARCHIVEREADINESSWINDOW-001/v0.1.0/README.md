# ArchiveReadinessWindow v0.1.0

Before retiring a legacy encryption profile, reviewers can check whether declared, independently reviewed archive-reading support spans every calendar day an archive cohort remains under retention. The report provides the first uncovered day and exact uncovered day count, including gaps between overlapping or adjacent support windows.

Run `python -I tool.py example.json` with Python 3.10+. Use the example JSON shape, opaque local profile/assessor IDs, ISO dates, and an explicit as-of date. A window is inclusive at both ends; the cohort owner’s own attestations do not count. A cohort whose retain-through day has passed is marked expired as of the supplied date. The example’s two contiguous windows cover one cohort through 2028-12-31. Moving the second window one day later leaves 2028-01-01 uncovered.

Exit 0: no declared coverage gaps, 1: gaps, 2: invalid input. Documentary review; the tool handles no ciphertext or keys and does not prove live archive restorability. Use independently approved source declarations.

Catalogue SEN-OF-14-03, Cryptographic migration review (extension). Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
