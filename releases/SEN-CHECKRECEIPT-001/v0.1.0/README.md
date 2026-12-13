# CheckReceipt 0.1.0

**Turn saved JUnit test results into a control evidence report.** CheckReceipt compares a predefined list of defensive control checks with a result file that already exists. It separates passed tests from missing, skipped, failed, retried or ambiguous results. Failed and skipped controls do not quietly count as passed.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-17-04, Control test reporting.

```sh
python tool.py policy.json example.xml > controls.json
```

Use Python 3.10+ and the exact policy format in the sample. Each control may map to several predefined check IDs. Match each check to one exact JUnit classname/name pair. In the sample one restore check passed and another was skipped, so the restore control needs review. Unknown testcases are counted separately; duplicate mapped cases require review even if they agree. The tool handles the non-namespaced UTF-8 subset produced by common test runners, with suite nesting and standard result markers. It does not accept doctypes, entity declarations or alternative XML encodings.

Exit 0 means each mapped check passed; 1 reports review; 2 rejects invalid inputs. Reports include the exact two input SHA-256 values, but omit testcase labels, result text, and console output. No tests are launched, no attachments are followed, and no network or device is accessed. Validate runner output provenance and test adequacy separately. Caps: 20,000 mappings, 50,000 cases, 32 nested suite levels, and 8 MiB per input.

Format reference: [pytest JUnit XML output](https://docs.pytest.org/en/latest/how-to/output.html#creating-junitxml-format-files).
