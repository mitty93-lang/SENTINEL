# WheelTagReceipt v0.1.0

Compare a saved Python wheel filename inventory to an explicit compatibility tag matrix for a single distribution and version. Flags missing tags, unexpected tags and files from the wrong release. Expands compressed dot-separated tag groups into the combinations they declare, with bounds.

Run `python -I tool.py example.json` with Python 3.10+. Use normalized lower-case distribution/version labels and exact required Python/ABI/platform tags. The example covers Linux and Windows x64. Replacing the Windows declaration with ARM64 flags one missing and one unexpected tag. Exit 0 exact coverage, 1 review, 2 malformed input. This checks filenames only, not wheel contents, metadata compatibility, package safety, signatures or installability. It never opens or installs a wheel.

[Python Packaging User Guide: Wheel distribution format](https://packaging.python.org/en/latest/specifications/binary-distribution-format/). Catalogue SEN-OF-07-02, software composition assessment extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
