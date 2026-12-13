# RasterReceipt PNG Container Review 0.1.0

RasterReceipt helps documentation and archive teams check the basic PNG container records of a local graphic without rendering it. It emits dimensions, color type, bit depth, interlace mode, named chunk counts, compressed data byte count and exact file digest. Chunk data, notes and the graphic itself are never displayed or extracted.

```sh
python -B -c "from pathlib import Path; Path('example.png').write_bytes(bytes.fromhex(Path('EXAMPLE-PNG.hex').read_text()))"
python -B tool.py example.png > receipt.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Give it a static PNG regular file up to 32 MiB and 20,000 chunks. It checks the signature, chunk bounds and CRC, applicable color-depth combinations and palette bounds, required header and ending chunks and basic IDAT sequencing. Unknown critical chunks, animation, missing end and trailing data are rejected. Exit 0 returns a structural receipt; exit 2 reports malformed or unsupported input. It does not decompress IDAT, guarantee that an image renders, verify complete PNG conformance, or validate file provenance. CRC is a corruption check, not authentication.

[PNG Specification, Third Edition](https://www.w3.org/TR/png/). Catalogue: SEN-CY-07-01 Binary format inspection. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
