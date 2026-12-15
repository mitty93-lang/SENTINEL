# LatencyBucketReceipt v0.1.0

Check whether saved cumulative latency evidence proves a service-level objective without assuming how observations are distributed within a bucket. An exact boundary yields an exact count. For a ceiling between boundaries, the neighboring cumulative counts bound the evidence. The review distinguishes known misses, unresolved bucket resolution, and insufficient sample size.

Run `python -I tool.py example.json` with Python 3.10+. Supply ascending inclusive millisecond boundaries followed by a final null boundary for the total. Counts must be nondecreasing and represent one already isolated observation interval; do not combine independent cumulative snapshots. Required percentages use integer basis points (9500 = 95%). The example proves 19/20 at 500 ms; at 400 ms it can only prove a lower bound of 5/20 with upper 19/20, so the same objective is unresolved.

Exit 0: all targets proven, 1: review needed, 2: invalid input. The tool reads a local aggregate packet, not a metric endpoint or event log, and makes no inference about individual observations or statistical generalization.

Catalogue SEN-OF-19-03, Detection engineering assessment extension for passive assurance only. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
