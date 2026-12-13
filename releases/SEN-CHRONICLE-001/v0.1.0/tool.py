# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""ChronicleSlate: compare cited, versioned public-policy observations offline."""
import argparse
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", re.ASCII)
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", re.ASCII)
CAP = 2 * 1024 * 1024
FIELDS = ("id", "title", "jurisdiction", "version", "status", "effective_on", "summary", "sources")
STATES = {"proposal", "adopted", "withdrawn", "superseded", "unclassified"}


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON key.")
        d[k] = v
    return d


def scope_object(value, fields):
    if type(value) is not dict or set(value) != set(fields):
        raise ValueError("Expected exact object fields: " + ", ".join(fields))
    return value


def token(value):
    if not isinstance(value, str) or KEY.fullmatch(value) is None:
        raise ValueError("Use short opaque record identifiers.")
    return value


def day(value):
    if not isinstance(value, str) or ISO.fullmatch(value) is None:
        raise ValueError("Expected YYYY-MM-DD.")
    return date.fromisoformat(value)


def plain(value, n):
    if not isinstance(value, str) or not 1 <= len(value) <= n or not value.isprintable() or value.strip() != value:
        raise ValueError("Expected bounded, printable text.")
    return value


def https(value):
    plain(value, 350)
    try:
        url = urlsplit(value)
        if url.scheme != "https" or not url.hostname or url.username is not None or url.password is not None or url.fragment or url.query:
            raise ValueError
        if not re.fullmatch(r"[a-z0-9.-]+", url.hostname, re.ASCII) or url.port not in (None, 443) or "\\" in value:
            raise ValueError
    except ValueError as e:
        raise ValueError("Evidence URL must be HTTPS without credentials, query or fragment.") from e


def read(raw):
    if len(raw) > CAP:
        raise ValueError("Input exceeds 2 MiB.")
    top = scope_object(json.loads(raw.decode("utf-8"), object_pairs_hook=unique), ("schema", "scope", "snapshots"))
    if top["schema"] != "sentinel.policy-snapshots.v1":
        raise ValueError("Unsupported input schema.")
    plain(top["scope"], 100)
    snaps = top["snapshots"]
    if type(snaps) is not list or not 1 <= len(snaps) <= 100:
        raise ValueError("Supply 1–100 snapshots.")
    previous = None
    for snap in snaps:
        scope_object(snap, ("observed_on", "entries"))
        observed = day(snap["observed_on"])
        if previous is not None and observed <= previous:
            raise ValueError("Snapshot dates must be unique and strictly increasing.")
        previous = observed
        items = snap["entries"]
        if type(items) is not list or len(items) > 2000:
            raise ValueError("A snapshot supports up to 2,000 rows.")
        seen = set()
        for row in items:
            scope_object(row, FIELDS)
            ident = token(row["id"])
            if ident in seen:
                raise ValueError("Duplicate policy ID in snapshot.")
            seen.add(ident)
            plain(row["title"], 120)
            plain(row["jurisdiction"], 80)
            token(row["version"])
            if not isinstance(row["status"], str) or row["status"] not in STATES:
                raise ValueError("Unknown supplied lifecycle label.")
            if row["effective_on"] is not None:
                day(row["effective_on"])
            plain(row["summary"], 600)
            sources = row["sources"]
            if type(sources) is not list or not 1 <= len(sources) <= 10:
                raise ValueError("Each row requires 1–10 cited sources.")
            cited = set()
            for source in sources:
                scope_object(source, ("url", "retrieved_on"))
                https(source["url"])
                if day(source["retrieved_on"]) > observed or source["url"] in cited:
                    raise ValueError("Evidence must have a unique URL and retrieval by observation date.")
                cited.add(source["url"])
            row["sources"] = sorted(sources, key=lambda source: source["url"])
    return top


def snapshot(top, when):
    cutoff = day(when)
    eligible = [s for s in top["snapshots"] if day(s["observed_on"]) <= cutoff]
    if not eligible:
        raise ValueError("No snapshot had been observed by that date.")
    return eligible[-1]


def diff(top, before, after):
    if day(before) > day(after):
        raise ValueError("From date follows to date.")
    old, new = snapshot(top, before), snapshot(top, after)
    left = {x["id"]: x for x in old["entries"]}
    right = {x["id"]: x for x in new["entries"]}
    updates = []
    for ident in sorted(left.keys() | right.keys()):
        a, b = left.get(ident), right.get(ident)
        if a is None:
            kind, changed = "newly_observed", []
        elif b is None:
            kind, changed = "not_in_later_snapshot", []
        elif a != b:
            changed = [k for k in FIELDS if a[k] != b[k]]
            kind = "evidence_changed" if changed == ["sources"] else "record_changed"
        else:
            continue
        updates.append({"id": ident, "kind": kind, "changed_fields": changed, "before": a, "after": b})
    return {"scope": top["scope"], "before_observed_on": old["observed_on"],
            "after_observed_on": new["observed_on"], "changes": updates}


def timeline(top, cutoff, ident):
    limit = day(cutoff)
    key = token(ident)
    chosen = [x for x in top["snapshots"] if day(x["observed_on"]) <= limit]
    if not chosen:
        raise ValueError("No snapshot had been observed by that date.")
    return {"scope": top["scope"], "id": key, "through": cutoff,
            "observations": [{"observed_on": s["observed_on"], "record": next(
                (x for x in s["entries"] if x["id"] == key), None)} for s in chosen]}


def make_csv(result):
    f = io.StringIO(newline="")
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "kind", "before_observed_on", "after_observed_on", "changed_fields", "input_sha256"])
    for row in result["changes"]:
        w.writerow([row["id"], row["kind"], result["before_observed_on"],
                    result["after_observed_on"], "|".join(row["changed_fields"]), result["input_sha256"]])
    return f.getvalue()


def main(argv=None):
    print(CREDIT, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    sub = p.add_subparsers(dest="action", required=True)
    d = sub.add_parser("diff"); d.add_argument("--from", dest="before", required=True); d.add_argument("--to", required=True)
    d.add_argument("--format", choices=["json", "csv"], default="json")
    t = sub.add_parser("timeline"); t.add_argument("id"); t.add_argument("--through", required=True)
    a = p.parse_args(argv)
    try:
        with a.input.open("rb") as stream:
            raw = stream.read(CAP + 1)
        top = read(raw)
        report = diff(top, a.before, a.to) if a.action == "diff" else timeline(top, a.through, a.id)
        report.update(input_sha256=hashlib.sha256(raw).hexdigest(), attribution=CREDIT)
        if getattr(a, "format", "json") == "csv":
            print(make_csv(report), end="")
        else:
            print(json.dumps(report, indent=2, ensure_ascii=True, sort_keys=True))
    except (OSError, ValueError, RecursionError) as e:
        p.exit(2, f"chronicleslate: {e}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
