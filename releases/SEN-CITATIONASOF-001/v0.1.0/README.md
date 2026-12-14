# CitationAsOf 0.1.0

CitationAsOf reconciles a research packet’s historical policy citations against the compiler’s own archived edition register. It checks effective date, selected edition and declared evidence digest, and labels pre-effective captures separately. The [eCFR](https://www.ecfr.gov/) illustrates why effective dates and archive editions differ; it is not the source of the fictional fixtures. This tool neither fetches sources nor interprets rules, classifies goods, or makes legal or transfer decisions.

Run `python tool.py example.json` with Python 3.10+. Supply the saved JSON shape in the example. Exit 0 means no declared coverage issue; 1 means review; 2 means invalid input. The maximum input is 8 MiB. This is an offline administrative report, not a system test. Catalogue SEN-CY-24-01. Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.
