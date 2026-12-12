#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Project creator: Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Evaluate declared control expectations against local synthetic observations."""
import argparse, json, sys
from pathlib import Path
CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result

def load(path):
    with Path(path).open(encoding="utf-8") as f:
        return json.load(f, object_pairs_hook=unique)

def evaluate(data):
    if not isinstance(data, dict) or set(data) != {"schema", "cases"} or data["schema"] != "sentinel-synthetic-v1":
        raise ValueError("invalid schema")
    cases = data["cases"]
    if not isinstance(cases, list) or not cases or len(cases) > 10000:
        raise ValueError("cases must contain 1–10000 records")
    seen, results = set(), []
    for case in cases:
        if not isinstance(case, dict) or set(case) != {"id", "expected", "observed"}:
            raise ValueError("invalid case")
        name = case["id"]
        if not isinstance(name, str) or not name.strip() or len(name) > 128 or name in seen:
            raise ValueError("invalid or duplicate case id")
        if type(case["expected"]) is not bool or type(case["observed"]) is not bool:
            raise ValueError("expected and observed must be booleans")
        seen.add(name)
        results.append({"id": name, "passed": case["expected"] == case["observed"]})
    passed = sum(r["passed"] for r in results)
    return {"scope": "synthetic fixture only", "passed": passed, "total": len(results), "results": results}

def main(argv=None):
    print(CREDIT, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fixture")
    a = p.parse_args(argv)
    try:
        result = evaluate(load(a.fixture))
        print(json.dumps(result, sort_keys=True))
        return 0 if result["passed"] == result["total"] else 1
    except (OSError, ValueError, UnicodeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
if __name__ == "__main__":
    sys.exit(main())
