# SeatWindow 0.1.0

SeatWindow helps a supervised training venue spot overlapping classroom bookings that exceed general or accessible seat capacity. It uses half-open UTC intervals, separate accessible capacity checks, and aggregate attendee counts. Back-to-back bookings do not overlap. It accepts no learners, lab settings, exercises, artifacts or environment access.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-05-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
