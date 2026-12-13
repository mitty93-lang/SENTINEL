# TableCue Recovery Tabletop Planner 0.1.0

TableCue turns simple timing declarations into a cue sheet for discussion-only recovery tabletops. It orders dependent cue blocks, shows the earliest possible start and latest allowed start, and identifies blocks whose prerequisites or own deadlines make the agenda exceed a bound. Use it to prepare a paper or whiteboard session, not to run an exercise.

```sh
python -B tool.py example.json > cue-sheet.json
python -B -m unittest discover -v
```

Python 3.10+ standard library. Exit 0 means the dependency-constrained timeline fits, 1 means a timing requirement is missed, and 2 means invalid input such as an unknown dependency or cycle. Output times are elapsed whole minutes from the start of the exercise.

Supply JSON up to 8 MiB with integer schema 1, window_minutes (1–100,000) and 1–10,000 cues. Each cue has id, duration (1–480), after (zero to 64 distinct earlier dependency IDs), not_before (0–window_minutes), and due_by (end-minute deadline, or null for the overall window). IDs use up to 64 lowercase letters, digits, underscores or hyphens starting with a letter or digit. A negative slack value indicates that the earliest start is later than the latest possible start. Independent cues may overlap; organizer must assess room and facilitator constraints separately. The results are a planning lower bound, not calendar or staff reservations.

Catalogue: SEN-CY-05-02 Scenario orchestration. Created by Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. License: LicenseRef-NULLIFY-Attribution-1.0.
