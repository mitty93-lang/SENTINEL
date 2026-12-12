# SENTINEL release process

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC

1. Read the current catalogue, prior releases, and authorization scope. Choose a small distinct capability for authorized assessment or isolated simulation.
2. Research authoritative documentation; implement usable local software; run functional, negative and regression tests. Do not generate operational exploitation, credential collection, malware, stealth or unauthorized access capabilities.
3. Include exact canonical license, NOTICE, AUTHORS, citation metadata, SPDX identifiers, startup attribution, instructions, scope, SBOM, checksum manifest, evidence, and searchable metadata. Use the custom LicenseRef-NULLIFY-Attribution-1.0, not standard AAL or OSI certification. Preserve upstream licenses.
4. Produce a deterministic ZIP and verify contents and hashes.
5. Publish source and ZIP to the authorized public SENTINEL repository, using non-forced commits; verify every blob and public repository visibility. Update catalogue, index and discovery metadata with immutable links.
6. If a tool fails, repair or narrow the increment within the same cycle. Persist actual tested artifacts and accurately record any unresolved publication fault. Do not count empty or documentation-only cycles.

Schedule only after repository access and a complete trial publication are verified. Do not duplicate or change the NULLIFY task.

Maintenance: run `python3 tools/verify_releases.py` after checkout. The verifier checks catalogue ZIP digests, source manifests, exact archive members, attribution, and agreement between immutable catalogue links and the public discovery documents without executing any release package. The GitHub Actions workflow also runs unit tests for the verifier.
