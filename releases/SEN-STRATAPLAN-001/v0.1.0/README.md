# StrataPlan 0.1.0

StrataPlan allocates a fixed documentary review budget across declared groups. It reserves minimum counts first, allocates the remainder proportionally to remaining population, and resolves fractional ties by group label. An impossible budget produces an explicit review decision without silently changing the inputs. It does not pick individual records, estimate confidence intervals or receive technical system information.

Run `python tool.py example.json` (Python 3.10+). Exit 0 allocates, 1 means infeasible and 2 means malformed. The example allocates 11 checks as 5, 4 and 2.

SEN-OF-22-03; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
