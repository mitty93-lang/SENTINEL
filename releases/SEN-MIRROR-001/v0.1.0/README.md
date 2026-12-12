# SENTINEL Offline Security Event Replay v0.1.0

Replay synthetic security telemetry into a local analyzer through JSONL. The tool orders events by fixture offset, preserves input order on ties, and emits each record with a synthetic marker. Event data remains data; the tool executes no event actions and has no network connector.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).

Run `python tool.py example.json` with Python 3.10+. Supply UTF-8 JSON with schema sentinel.synthetic-fixture.v1 and an events array. Each event contains a unique id, a nonnegative integer offset_ms, and an event object. Default is immediate output; `--speed 1` follows fixture time, `--speed 2` is twice as fast. Paced runs must fit within 60 seconds. JSONL goes to stdout. Attribution, counts and errors go to stderr. Exit 2 indicates invalid input or failed output; exit 0 indicates a complete replay.
