# RestoreHorizon 0.1.0

RestoreHorizon computes a lower bound on tabletop restore duration from saved stage durations and dependencies. It reports a critical path and deadline margin assuming unconstrained parallelism. The sample completes in 15 minutes, not 18, because inspection and restoration can run concurrently. This is a planning estimate, not a measured recovery time. No credentials, endpoints, actions or live restoration.

Run `python tool.py example.json` (Python 3.10+). Exits 0 within budget, 1 over budget, 2 malformed.

SEN-OF-11-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
