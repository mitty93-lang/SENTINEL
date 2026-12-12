# SENTINEL Classroom Kit Snapshot v0.1.0

**Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.** Development assistance: Clueweld (ChatGPT). Release SEN-KIT-001; market capability SEN-CY-05-04, Environment reproducibility.

Capture the exact handouts, facilitator notes and worksheets used in a classroom exercise. The snapshot stores content by hash, so identical files share an object. A pinned lock digest lets an instructor restore the same materials into a fresh directory after the original source has been removed. The tool does not run scripts, provision hosts, or build a cyber range.

```sh
python tool.py capture . example-plan.json classroom-snapshot
python tool.py restore classroom-snapshot classroom-copy --lock-sha256 DIGEST_FROM_CAPTURE
python -m unittest -v
python package.py
```

The plan declares the kit name, version and up to 128 relative paths with roles: handout, facilitator, reference or worksheet. Paths use lowercase portable names, without links or device names. Only UTF-8 .md, .txt and .csv content is supported. Use plain classroom materials you have permission to distribute; nothing is rendered or evaluated. Keep the snapshot and its digest separately. A matching digest establishes bytes against that pin, not the instructor's identity. The new output path must not exist; validate results before using a directory from a failed write. The total byte cap is 16 MiB. Python 3.10+, standard library.

[Provenance](PROVENANCE.md) · [License](LICENSE) · [Test evidence](TEST-RESULTS.txt)
