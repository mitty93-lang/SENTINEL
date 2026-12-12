# SENTINEL File Evidence Manifest v0.1.0

Record SHA-256, size and modification time for user-provided files without executing or interpreting the files. Output contains basenames, not absolute paths. The collector reads each file once and rejects non-regular inputs and detected changes during reading.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

With Python 3.10 or newer, run `python tool.py example.txt`. Supply one or more local files with distinct basenames. Results go to stdout as JSON only after all files are processed. Attribution and errors go to stderr. Exit 0 indicates success; exit 2 indicates invalid or unreadable evidence. The manifest captures bytes and selected filesystem metadata; it does not establish acquisition history or prove when a file was created.
