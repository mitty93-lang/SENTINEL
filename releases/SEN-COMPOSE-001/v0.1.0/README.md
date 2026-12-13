# SENTINEL Compose Hardening Inventory v0.1.0

## About

The inventory turns an exported Docker Compose configuration into a review list that service owners can use before deployment or when checking existing project settings. It groups declared elevated privilege, shared host namespaces, added capabilities, root users, writable host binds, and settings that deserve manual inspection. This fits container configuration assurance and review workflows. Public source lets teams inspect each rule and validate the same export without sending configuration files to a hosted scanner.

The tool reads a local JSON file. It does not invoke Docker, start containers, apply changes, or use networks. The report omits environment values, image paths, mount sources and mount targets. It retains service names and reviewed field names, which may still identify internal components.

## Quick start

Extract the ZIP and use Python 3.11+:

```sh
python tool.py example-compose.json
python tool.py example-compose.json --format csv
python -m unittest discover -q
```

The example reports two priority findings for `queue-review`: it declares privileged mode and a shared host namespace. The `isolated-worker` has no findings within the implemented rules. JSON includes all services; CSV contains findings only and is suited to triage in a spreadsheet. Add `--fail-on-priority` for an exit code of 3 when priority findings exist. Invalid or non-normalized input exits 2 and produces no partial report.

## Supported input

Use a resolved JSON export from a Compose project you administer, created with `docker compose config --format json`. Review the resolved file before sharing it because export generation can interpolate local values. Provide normalized mount objects rather than short mount strings. The tool reviews at most 3,000 services and will not read export files over 8 MiB. Settings absent from the declaration receive their documented review status; an absent user override does not prove the container runs as root.

Declared settings do not prove how a deployed container was started, what user its image sets, which engine settings are in force, or whether a particular exception is justified. Confirm findings with the service owner before changing a live deployment. Background and rule semantics: [Docker Compose Container specification](https://docs.docker.com/reference/compose-file/container-spec/).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0. [Provenance](PROVENANCE.md) · [Test evidence](TEST-RESULTS.txt)
