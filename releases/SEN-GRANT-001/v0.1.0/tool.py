# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC
"""Reconcile direct grant differences against approved changes in local JSON."""
from argparse import ArgumentParser
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC — https://github.com/mitty93-lang/SENTINEL"
MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50_000
EDGES = ("principal", "resource", "permission")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/@-]{0,127}", re.ASCII)
FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def unique(pairs):
    output = {}
    for k, value in pairs:
        if k in output:
            raise ValueError("duplicate JSON key")
        output[k] = value
    return output


def read(path):
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("input must be a regular file, not a symlink")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("input must be a regular file")
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input exceeds 8 MiB")
    return json.loads(raw, object_pairs_hook=unique), hashlib.sha256(raw).hexdigest()


def fields(doc, names):
    if type(doc) is not dict or set(doc) != set(names):
        raise ValueError("unexpected record fields")
    return doc


def ident(value):
    if type(value) is not str or not ID.fullmatch(value):
        raise ValueError("invalid identifier")
    return value


def stamp(value):
    point = datetime.strptime(value, FORMAT)
    if point.strftime(FORMAT) != value:
        raise ValueError("timestamp must be whole-second UTC")
    return point


def rows(value):
    if type(value) is not list or len(value) > MAX_ROWS:
        raise ValueError("expected at most 50000 rows per input")
    return value


def edge(record):
    return tuple(ident(record[k]) for k in EDGES)


def snapshot(doc):
    fields(doc, ("scope", "captured_at", "grants"))
    scope, captured = ident(doc["scope"]), stamp(doc["captured_at"])
    out = set()
    for row in rows(doc["grants"]):
        key = edge(fields(row, EDGES))
        if key in out:
            raise ValueError("duplicate direct grant")
        out.add(key)
    return scope, captured, out


def approvals(doc):
    fields(doc, ("scope", "approvals"))
    out = {}
    for row in rows(doc["approvals"]):
        fields(row, (*EDGES, "action", "ticket", "approved_at", "expires_at"))
        action = row["action"]
        if action not in ("grant", "revoke"):
            raise ValueError("unknown action")
        start, end = stamp(row["approved_at"]), stamp(row["expires_at"])
        if end < start:
            raise ValueError("approval expiry precedes approval")
        key = (action, *edge(row))
        if key in out:
            raise ValueError("ambiguous approvals for the same change")
        out[key] = (ident(row["ticket"]), start, end)
    return ident(doc["scope"]), out


def reconcile(before_doc, after_doc, approved_doc):
    scope, begin, old = snapshot(before_doc)
    after_scope, end, new = snapshot(after_doc)
    approval_scope, directory = approvals(approved_doc)
    if len({scope, after_scope, approval_scope}) != 1:
        raise ValueError("snapshot and approval scopes differ")
    if not begin < end:
        raise ValueError("after capture must follow before capture")
    changes = {("grant", *e) for e in new-old} | {("revoke", *e) for e in old-new}

    def describe(key):
        return {"action":key[0], **dict(zip(EDGES,key[1:]))}

    report = []
    for key in sorted(changes | directory.keys()):
        approval = directory.get(key)
        seen = key in changes
        result = describe(key)
        if approval is None:
            result["status"] = "unexplained_change"
        else:
            ticket, start, expiry = approval
            result["ticket"] = ticket
            covers = start <= begin and end <= expiry
            if covers:
                result["status"] = "matched" if seen else "approved_change_not_observed"
            else:
                result["status"] = "approval_does_not_cover_window" if seen else "out_of_window_no_change"
        report.append(result)
    counts = {k: 0 for k in ("matched","unexplained_change","approved_change_not_observed",
                              "approval_does_not_cover_window","out_of_window_no_change")}
    for item in report:
        counts[item["status"]] += 1
    return {"schema_version":1,"scope":scope,"before":before_doc["captured_at"],"after":after_doc["captured_at"],
            "before_grants":len(old),"after_grants":len(new),"observed_changes":len(changes),"counts":counts,"records":report}


def main(argv=None):
    print(CREDIT,file=sys.stderr)
    p=ArgumentParser(description=__doc__)
    for key in ("before","after","approvals"):
        p.add_argument(key)
    p.add_argument("--require-reconciled",action="store_true",
                   help="return 3 for unexplained, out-of-window observed, or unapplied approved changes")
    a=p.parse_args(argv)
    try:
        inputs=[read(x) for x in (a.before,a.after,a.approvals)]
        report=reconcile(*(x[0] for x in inputs))
        report["input_sha256"]=dict(zip(("before","after","approvals"),(x[1] for x in inputs)))
    except (OSError,ValueError,TypeError,RecursionError) as exc:
        p.exit(2,f"{exc}\n")
    print(json.dumps(report,sort_keys=True,indent=2))
    c=report["counts"]
    return 3 if a.require_reconciled and any(c[k] for k in ("unexplained_change","approved_change_not_observed","approval_does_not_cover_window")) else 0


if __name__ == "__main__":
    raise SystemExit(main())
