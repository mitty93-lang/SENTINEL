# SENTINEL Security Tabletop Runner v0.1.0

SEN-HUMAN-001: Render and score labeled, fictional security exercises without collecting participant identities or contacting anyone. The included bank covers recovery verification and evidence handling. Render exercises for participants without answer keys. Score responses locally, preserving correct, incorrect, and unanswered outcomes.

```
python tool.py exercise-bank.json --topic Recovery
python tool.py exercise-bank.json --score answers.json
python -m unittest -v
```

Python 3.10+, standard library. Supply fictional scenarios in the demonstrated bank format. For scoring, pass a JSON object that maps exercise IDs to choice IDs. The score includes a checksum of the exact rendered exercise selection. Exit 0 means the requested operation completed; exit 2 rejects invalid inputs. Keep the bank private while administering an exercise if participants should not see the answer keys.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
