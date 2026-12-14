# DisclosureCalendar 0.1.0

DisclosureCalendar helps researchers review routine public accountability reporting against an explicit publication calendar. Feed it saved aggregate publication data and a user-defined series/month/metric inventory. It distinguishes declared zero from suppressed, uncollected, pending or overdue values and identifies late publications. It applies no legal standard, collects no records and accepts no case-level, vendor, target or technical activity data.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-OF-18-02. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
