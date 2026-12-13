# BriefPage 0.1.0

BriefPage turns planned security checks and recorded outcomes into a standalone HTML briefing for owners, auditors and stakeholders. It shows unfinished work without quietly rolling it into the results: a planned check with no outcome stays **Unassessed**, distinct from an explicit **Not applicable** decision.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-23-03, Report generation.

## Run it
Use Python 3.10 or newer. No installation is needed beyond Python.

```sh
python tool.py example.json > briefing.html
python tool.py --summary-only example.json > summary.html
```

Open the file in a browser or print it to PDF using the browser's print dialog. The sample gives one of each result across two areas. The generated HTML is UTF-8, self-contained, and has no links, script, form, or external assets. Windows PowerShell 5.1 users should run the commands through Command Prompt to preserve the directly emitted UTF-8 bytes.

## Use your data
Copy the exact UTF-8 JSON structure in `example.json`: schema (integer 1), title, checks, outcomes. Each check needs a unique lowercase ID, an area and a display label. Each recorded outcome identifies an existing check, a state (`pass`, `follow_up` or `not_applicable`) and a local evidence ID. Absence is automatically counted as unassessed. IDs are 1–64 characters of lowercase ASCII letters, digits, dashes or underscores, starting with a letter or digit. Caps: 5,000 checks, 5,000 outcomes and 2 MiB. Input stays unchanged.

Use only presentation-approved text and opaque IDs. Summary mode omits check labels, check IDs and evidence IDs but still shows title, area labels and input SHA-256. It is not a redaction tool. The SHA identifies the packet's exact bytes for reconciliation. BriefPage does not open evidence IDs or adjudicate findings. Exit 0 emits a report even when outcomes require follow-up; exit 2 rejects malformed input.

Tables use captions and header scope following the [W3C accessible tables tutorial](https://www.w3.org/WAI/tutorials/tables/).
