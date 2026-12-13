# PlanGuard RDS 0.1.0

PlanGuard RDS helps infrastructure reviewers check saved Terraform plan declarations for AWS database backup retention, storage encryption, deletion protection, and proposed deletes or replacements. Unknown, unavailable and sensitive values are reported separately and do not pass review. The report uses the entry index instead of reproducing resource addresses or other settings.

```sh
python -B tool.py example.json --min-backup-days 7 > plan-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Provide a local JSON Terraform plan file that is authorized for offline handling, at most 8 MiB with format_version major 1 and up to 30,000 resource_changes entries. Use these files on a trusted workstation: plan JSON can contain sensitive plaintext. PlanGuard reads managed aws_db_instance and aws_rds_cluster entries; everything else is excluded. Backup minimum defaults to 7 days and accepts values 1–35. Unknown and sensitive markers on reviewed controls keep them out of confirmed coverage. Exact delete-only entries report deletion; either Terraform replacement order reports replacement and evaluates the planned new values. No Terraform invocation, cloud sign-in, remote lookup, plan changes or deployment.

Exit 0 means all examined RDS declarations met the chosen checks, 1 means findings or no managed RDS declarations, and 2 means invalid or unsupported input. These are checks on saved declarations only, not audits of running services or backups.

Reference: [Terraform JSON output format](https://developer.hashicorp.com/terraform/internals/json-format). Catalogue: SEN-CY-11-01 Infrastructure-as-code review. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
