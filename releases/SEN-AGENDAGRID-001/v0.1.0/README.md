# AgendaGrid Scenario Coverage 0.1.0

AgendaGrid helps exercise coordinators see whether a discussion-only resilience tabletop agenda covers each required rehearsal objective with the correct roles in the room. Use it for topics such as service restoration handoff or customer updates. It reports uncovered objectives, sessions with missing roles, and distinct fully staffed discussion blocks. It does not simulate, execute or contact participants, systems or networks.

```sh
python -B tool.py example.json > agenda-review.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means all planned objectives meet coverage, 1 means an objective is missing or partial, and 2 means invalid input. The source agenda is never changed.

Provide JSON up to 8 MiB with integer schema 1, required and sessions. Each of 1–2,000 required objectives has objective, roles (1–128 unique labels), and min_sessions (1–50). Each of 1–10,000 sessions has id, minutes (1–480), roles (1–128 unique labels) and objectives (1–128 existing objective IDs). Labels use lowercase letters, digits, hyphens and underscores, start with a letter or digit and contain at most 64 characters. Sessions and requirements use unique IDs. An objective qualifies for a session only when every required role appears together. A session may cover multiple objectives without adding minutes more than once. Review counts reflect the agenda only; no attendance or outcomes are inferred.

SENTINEL catalogue: SEN-CY-04-02 Scenario coverage. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
