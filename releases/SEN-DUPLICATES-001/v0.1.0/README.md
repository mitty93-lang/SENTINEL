# ReportKin v0.1.0 | SENTINEL

**Catalogue: SEN-CY-21-02, Duplicate report management.**

**About.** ReportKin gives disclosure coordinators a repeatable way to organize repeat submissions before changing any records. It groups local report metadata by exact asset, finding type and root-cause key. The output distinguishes suggested matches from reviewer-approved links and kept-separate cases. Open source makes the grouping, earliest-report selection and receipt checks inspectable. Nothing connects to a disclosure platform or changes ticket states.

**Quick start** (Python 3.10+, standard library):
```sh
python tool.py example-reports.csv
python tool.py example-reports.csv --decisions example-decisions.json
python -m unittest -q
```
The second command confirms one example duplicate and retains one distinct report. Output includes receipt hashes for the exact input and review decisions. Original report IDs appear in the report; title, findings text, asset keys and proof artifacts do not.

**Inputs.** Export the CSV fields shown in the example, in order. Use UTC reception times and one of `open`, `resolved`, or `withdrawn`. Operator-defined keys are case-sensitive. Exclude secret or personal data from input fields. The oldest eligible report is canonical; stable IDs break ties, and withdrawn reports are excluded. The program will not accept a decision that points to a different group or changes the canonical record. A matching key is a review lead; prior fixes and related but distinct reports still require triage. The exposed command writes JSON to stdout and attribution to stderr.

Created by **Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC**.
