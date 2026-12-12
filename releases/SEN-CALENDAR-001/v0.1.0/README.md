# SENTINEL Disclosure Milestone Calendar v0.1.0

Export explicitly supplied disclosure milestones as an iCalendar file for local import. This tool computes no dates, sends no notices, and does not open or update any calendar account.

```sh
python tool.py example-milestones.json > milestones.ics
python -m unittest -q
```

Use the JSON schema shown in the sample. Supply an opaque `calendar_id`, opaque case and milestone IDs, and one of `received`, `review`, `coordination` or `closure`. Each entry needs an all-day date in `YYYY-MM-DD`, a UTC update timestamp in `YYYY-MM-DDTHH:MM:SSZ` and a nonnegative numeric `sequence`. For corrected events, keep the calendar, case and milestone IDs stable, increment the sequence, and update the timestamp. This preserves the event UID. Calendar clients differ in how they handle repeated file imports; test updates in a separate local calendar before replacing an existing import.

The exported events are marked private and do not block availability. The private marker is not encryption or a sharing control. Use only opaque case IDs and keep the generated file in an authorized location. The tool accepts up to 5,000 milestones in a 2 MiB regular file and rejects extra input fields. Python 3.10+ standard library; no network dependency.

Market capability: SEN-CY-21-03. [Provenance](PROVENANCE.md) · [Qualification](TEST-RESULTS.txt).

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT). License: LicenseRef-NULLIFY-Attribution-1.0.
