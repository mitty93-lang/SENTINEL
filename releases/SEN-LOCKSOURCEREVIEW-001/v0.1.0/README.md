# LockSourceReview 0.1.0

Review saved npm package-lock JSON version 3 against a local allowlist of HTTPS registry hosts. Checks exact allowed host and a canonical single SHA-512 SRI declaration; output is counts only. An integrity string is not proof that bytes were checked. The subset excludes workspace symlinks, nonregistry entries and older lock versions. No installs, network, fetches or execution. [npm lock format](https://docs.npmjs.com/cli/v8/configuring-npm/package-lock-json/).

Python 3.10+: `python tool.py example.json`; exit 0 meets policy, 1 review, 2 unsupported input.

SEN-OF-07-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
