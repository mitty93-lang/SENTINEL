# RestoreAppointmentReview v0.1.0

Check whether two saved administrative availability calendars have a continuous overlap long enough for a restore tabletop or drill. Coalesces touching or overlapping periods without double-counting; reports the first eligible start and longest common window. It never books calendars or restores data.

Run `python -I tool.py example.json` with Python 3.10+. Supply UTC minute intervals, start inclusive and end exclusive, and the required continuous minutes. The sample merges two touching windows and finds 70 common minutes beginning 10:50 UTC; raising the required length to 71 flags review with no proposed start. Exit 0 suitable windows, 1 review, 2 invalid. This reports administrative availability only, not actual recovery duration, capability or authorization.

Catalogue SEN-OF-11-03, cloud architecture assurance scheduling extension. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
