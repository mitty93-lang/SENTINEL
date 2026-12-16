# QuorumDelay v0.1.0

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY

Compare the evidence available at a cutoff with a retrospective verdict including delayed reports.

Supply [cutoff, maximum age, minimum families, records]. Each record is [nonblank family, observed tick, received tick, boolean]. Ticks and age are nonnegative integers. Receipt cannot precede observation. Only observations in [cutoff minus age, cutoff] qualify. Each family votes once using its latest observation. Equal-time conflicts abstain. Return [original verdict, retrospective verdict, changed family votes]. The original view includes only reports received by cutoff. The retrospective view admits later arrivals for the same observation interval. Reaching the positive integer minimum on both sides means split, one side means corroborated or contradicted, otherwise insufficient. Source identities and times are caller supplied. Reference https://docs.python.org/3/library/json.html

## Quick start

Run `python main.py` with Python 3 and paste this JSON on standard input, then send EOF.

`[3, 2, 1, [["a", 1, 1, true], ["a", 2, 4, false]]]`

Expected JSON output is `["corroborated", "contradicted", [["a", "positive", "negative"]]]`. Invalid input exits with code 2. The tool runs offline using the Python standard library. The examples are synthetic. Run `python test.py` to check the ordinary, invalid and regression fixtures and attribution. Rebuild with `python package.py OUTPUT.zip`.
