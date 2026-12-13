# SENTINEL OrchardScope Package Metadata Inventory v0.1.0

**Catalogue entry: SEN-CY-13-03 — Package metadata inspection.**

## About

OrchardScope reads the release metadata inside a local iOS app package and lists the main app and its direct extensions. Mobile QA and assurance teams can use it to check bundle IDs, release and build versions, declared minimum OS, supported platforms and the presence of named device-use disclosures before release. It fits mobile package assurance and works without an Apple account, a connected device, or an installed app. Publishing the parser makes the selected metadata and evidence digests independently reproducible.

## Quick start

Extract the ZIP and use Python 3.11+:

```sh
python make_example.py demo.ipa
python tool.py demo.ipa
python tool.py demo.ipa --format csv
python -m unittest discover -q
```

The sample lists `org.example.orchard` and its direct extension, `org.example.orchard.share`. Each row includes a SHA-256 fingerprint of its `Info.plist`; the document includes a SHA-256 fingerprint of the whole input package. CSV returns one row per component for comparison or ingestion.

## Inputs and output

Pass up to 32 local IPA archives or standalone XML/binary plist files. For IPA, OrchardScope reads one `Payload/*.app/Info.plist` plus direct `PlugIns/*.appex/Info.plist` entries. It streams the package to calculate its digest and parses only those metadata entries. It never extracts the archive to disk or runs or loads code from it. It reports description key names but omits human-written disclosure text, bundle metadata values outside the requested fields, provisioning profiles and executable contents.

The tool reads version and deployment declarations, not signing status, runtime permissions, actual device compatibility or what the application does. IPA size is capped at 1 GiB, metadata at 512 KiB per plist, and direct extensions at 128. Exit 2 means invalid input and emits no partial report.

Source reference: [Apple Bundle Configuration](https://developer.apple.com/documentation/bundleresources/bundle-configuration). Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. LicenseRef-NULLIFY-Attribution-1.0. [Provenance](PROVENANCE.md) · [Test results](TEST-RESULTS.txt).
