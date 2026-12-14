# TimingRegression 0.1.0

Compare two saved JUnit XML reports in a JSON envelope. Join unique `classname` and `name`; compare required timing in exact integer microseconds and flag increases above the percent cap and at or above the absolute floor. Failed, skipped, new and missing cases require review separately. Does not run suites, load external XML resources, or establish statistical repeatability.

Run `python tool.py example.json` on Python 3.10+. Exit 0 passes the policy, 1 requires review, 2 rejects malformed input. No network or target operations.

SEN-CY-17-04; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
