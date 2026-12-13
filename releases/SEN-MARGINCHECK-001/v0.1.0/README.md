# MarginCheck 0.1.0

**Keep uncertain measurements from becoming confident control passes.** MarginCheck compares saved operational timing evidence with approved lower and upper limits. It separates measurements fully within the range from measurements fully outside it and intervals that overlap a boundary.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-17-03, Validation evidence.

```sh
python tool.py example.json > margin-review.json
```

Use Python 3.10+ and the example's exact fields. Declare each control's inclusive duration range and maximum evidence age. Provide a dated duration, symmetric uncertainty and opaque receipt alias per control. Use integer seconds or milliseconds; conversions are exact. The interval is duration ± uncertainty, clipped at physical zero. The example reaches exactly five seconds at its upper uncertainty limit and passes. Increase that uncertainty by one millisecond to see the review state. Missing, stale and future records do not pass. Dates are YYYY-MM-DD and the as-of date is inclusive.

Exit 0 means every supplied control has current in-range evidence; 1 returns review findings; 2 rejects malformed inputs. Output includes receipt IDs and the packet SHA-256. The tool does not validate the instrument, estimate uncertainty, measure a real system or authorize use of a control. Prepare and validate measurement uncertainty separately. Limits: 10,000 rows per array, 8 MiB total.
