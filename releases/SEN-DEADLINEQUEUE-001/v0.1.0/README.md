# DeadlineQueue 0.1.0

DeadlineQueue helps a defensive reporting desk estimate what its proposed review calendar can handle. Each item needs one slot; when eligible items compete, the earliest deadline is scheduled first, with ties by opaque case label. It reports simulated assignment, lateness and unscheduled work. The schedule is a heuristic, not a guaranteed minimum number of late cases. No messages, reports, private identifiers, live systems or real scheduling actions.

Run `python tool.py example.json` (Python 3.10+). Exit 0 assigns all on time; 1 indicates late or unscheduled; 2 means malformed.

SEN-CY-17-02; Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
