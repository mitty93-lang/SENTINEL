# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""PulseSieve: review heartbeat evidence against expected time slots."""
import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:Z|[+-][0-9]{2}:[0-9]{2})", re.ASCII)
KEY = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", re.ASCII)
CAP = 8 * 1024 * 1024


def stamp(text):
    if not isinstance(text, str) or not TIME.fullmatch(text):
        raise ValueError("Expected RFC 3339 seconds and explicit numeric offset.")
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        raise ValueError("Invalid timestamp.") from None


def fmt(t):
    return t.isoformat(timespec="seconds").replace("+00:00", "Z")


def ident(s):
    if not isinstance(s, str) or not KEY.fullmatch(s):
        raise ValueError("Expected an opaque feed ID.")
    return s


def unique(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON field.")
        d[k] = v
    return d


def parse_plan(raw):
    if len(raw) > 65536:
        raise ValueError("Plan exceeds 64 KiB.")
    p = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
    if type(p) is not dict or set(p) != {"start", "end", "feeds"}:
        raise ValueError("Plan requires start, end and feeds.")
    a,b = stamp(p["start"]),stamp(p["end"])
    seconds = int((b-a).total_seconds())
    if not 1 <= seconds <= 31 * 86400:
        raise ValueError("Supply a positive window of at most 31 days.")
    if type(p["feeds"]) is not list or not 1 <= len(p["feeds"]) <= 100:
        raise ValueError("Provide 1–100 feeds.")
    feeds = {}
    slots = 0
    for line in p["feeds"]:
        if type(line) is not dict or set(line) != {"id","interval_seconds","tolerance_seconds"}:
            raise ValueError("Each feed requires id, interval_seconds and tolerance_seconds.")
        k = ident(line["id"])
        i,t = line["interval_seconds"],line["tolerance_seconds"]
        if k in feeds or type(i) is not int or type(t) is not int or not 1 <= i <= seconds or not 0 <= t < i or seconds % i:
            raise ValueError("Duplicate feed or invalid cadence: window must contain whole slots; tolerance must be smaller than cadence.")
        n = seconds // i
        slots += n
        if slots > 100000:
            raise ValueError("Plan exceeds 100,000 slots.")
        feeds[k] = (i,t,n)
    return a,b,feeds


def summarize(plan, evidence):
    if len(evidence) > CAP:
        raise ValueError("Evidence exceeds 8 MiB.")
    a,b,feeds = parse_plan(plan)
    rows = csv.reader(io.StringIO(evidence.decode("utf-8-sig"),newline=""),strict=True)
    if next(rows,None) != ["feed_id","observed_at"]:
        raise ValueError("CSV header must be feed_id,observed_at.")
    hit={k:set() for k in feeds}
    duplicates={k:0 for k in feeds}
    outside={k:0 for k in feeds}
    out_of_tolerance={k:0 for k in feeds}
    timestamps={k:set() for k in feeds}
    for rownum,row in enumerate(rows, 2):
        if rownum > 100001:
            raise ValueError("Evidence exceeds 100,000 rows.")
        if len(row) != 2 or row[0] not in feeds:
            raise ValueError(f"Unknown feed or invalid row {rownum}.")
        k, when = row[0],stamp(row[1])
        if when in timestamps[k]:
            duplicates[k]+=1
            continue
        timestamps[k].add(when)
        if not a<=when<b:
            outside[k]+=1
            continue
        i,t,_ = feeds[k]
        slot, delay=divmod(int((when-a).total_seconds()),i)
        if delay>t:
            out_of_tolerance[k]+=1
            continue
        hit[k].add(slot)
    result=[]
    for k,(i,t,n) in sorted(feeds.items()):
        spans=[]
        missing_start=None
        for at in range(n+1):
            missing=at<n and at not in hit[k]
            if missing and missing_start is None:
                missing_start=at
            elif not missing and missing_start is not None:
                spans.append({"first_expected":fmt(a+timedelta(seconds=i*missing_start)),
                              "end_exclusive":fmt(a+timedelta(seconds=i*at)),
                              "slots":at-missing_start})
                missing_start=None
        result.append({"feed_id":k,"expected_slots":n,"evidenced_slots":len(hit[k]),
                       "duplicate_observations":duplicates[k],"out_of_window":outside[k],
                       "outside_tolerance":out_of_tolerance[k],"missing_intervals":spans})
    return {"start":fmt(a),"end":fmt(b),"feeds":result,
            "complete":all(not f["missing_intervals"] for f in result),
            "plan_sha256":hashlib.sha256(plan).hexdigest(),
            "evidence_sha256":hashlib.sha256(evidence).hexdigest(),
            "attribution":CREDIT}


def read(path, maximum):
    with Path(path).open("rb") as f:
        return f.read(maximum+1)


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("evidence")
    parser.add_argument("--fail-on-gap",action="store_true")
    a=parser.parse_args()
    try:
        r=summarize(read(a.plan,65536),read(a.evidence,CAP))
    except (OSError,ValueError,csv.Error,RecursionError) as e:
        parser.exit(2,f"pulsesieve: {e}\n")
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(a.fail_on_gap and not r["complete"])


if __name__ == "__main__":
    sys.exit(main())
