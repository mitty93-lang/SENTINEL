# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Compile explicit cryptographic usage exports into a local review inventory."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
LIMIT = 2 * 1024 * 1024
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+:-]{0,95}", re.ASCII)
ALG = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+ -]{0,95}", re.ASCII)
USES = {"signature", "key-establishment", "encryption", "authentication", "hash", "other"}
FIELDS = {"asset", "component", "version", "algorithm", "purpose", "owner", "evidence"}
SCHEMA = "sentinel.crypto-usage.v1"


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate object key")
        d[k] = v
    return d


def read(path):
    if not path.is_file():
        raise ValueError("each input must be a regular file")
    with path.open("rb") as f:
        b = f.read(LIMIT + 1)
    if len(b) > LIMIT:
        raise ValueError("input exceeds 2 MiB")
    return json.loads(b.decode("utf-8"), object_pairs_hook=unique), hashlib.sha256(b).hexdigest()


def string(value, pattern=TOKEN):
    if not isinstance(value, str) or not pattern.fullmatch(value):
        raise ValueError("invalid identifier or algorithm label")
    return value


def norm(value):
    return " ".join(string(value, ALG).upper().split())


def exact(obj, fields):
    if not isinstance(obj, dict) or obj.keys() != fields:
        raise ValueError("unexpected or missing fields")


def compile_inventory(inputs, rules):
    exact(rules, {"schema", "aliases", "review"})
    if rules["schema"] != "sentinel.crypto-review.v1" or not isinstance(rules["aliases"], dict) or not isinstance(rules["review"], list):
        raise ValueError("invalid review rules")
    aliases = {}
    for raw, target in rules["aliases"].items():
        key, label = norm(raw), norm(target)
        if key in aliases:
            raise ValueError("alias repeats a normalized label")
        aliases[key] = label
    if any(target in aliases and aliases[target] != target for target in aliases.values()):
        raise ValueError("alias targets must be canonical and cannot chain")
    review = {norm(label) for label in rules["review"]}
    if any(aliases.get(label, label) != label for label in review):
        raise ValueError("review labels must be canonical")
    groups = {}
    seen = set()
    received = 0
    for export, digest in inputs:
        exact(export, {"schema", "records"})
        if export["schema"] != SCHEMA or not isinstance(export["records"], list):
            raise ValueError("invalid usage export")
        seen.add(digest)
        for row in export["records"]:
            received += 1
            if received > 20000:
                raise ValueError("inputs exceed 20,000 observations")
            exact(row, FIELDS)
            asset, comp, version, owner, evidence = (string(row[k]) for k in ("asset", "component", "version", "owner", "evidence"))
            purpose = string(row["purpose"])
            if purpose not in USES:
                raise ValueError("invalid usage purpose")
            raw = norm(row["algorithm"])
            label = aliases.get(raw, raw)
            key = (asset, comp, version, purpose, label)
            owners, refs, declared = groups.setdefault(key, (set(), set(), set()))
            owners.add(owner)
            refs.add((digest, evidence))
            declared.add(raw)
    by_label = defaultdict(set)
    inventory = []
    for (asset, comp, version, purpose, label), (owners, refs, declared) in sorted(groups.items()):
        by_label[label].add(asset)
        inventory.append({"asset": asset, "component": comp, "version": version, "purpose": purpose,
                          "algorithm": label, "declared_labels": sorted(declared), "owners": sorted(owners),
                          "evidence": [{"input_sha256": digest, "id": key} for digest, key in sorted(refs)],
                          "review": label in review or len(owners) > 1,
                          "review_reasons": (["listed_algorithm"] if label in review else []) +
                                            (["owner_conflict"] if len(owners) > 1 else [])})
    return {"schema": "sentinel.crypto-inventory.v1", "attribution": CREDIT,
            "inputs_sha256": sorted(seen),
            "assets_per_algorithm": {key: len(value) for key, value in sorted(by_label.items())},
            "review_rows": sum(row["review"] for row in inventory), "inventory": inventory}


def main():
    p = argparse.ArgumentParser(description=__doc__, epilog=CREDIT)
    p.add_argument("sources", nargs="+", type=Path)
    p.add_argument("--rules", required=True, type=Path)
    args = p.parse_args()
    try:
        if len(args.sources) > 16:
            raise ValueError("accepts at most 16 usage exports")
        rules, rule_hash = read(args.rules)
        result = compile_inventory((read(path) for path in args.sources), rules)
        result["rules_sha256"] = rule_hash
    except (OSError, ValueError, RecursionError) as exc:
        print(f"SENTINEL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(CREDIT, file=sys.stderr)
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
