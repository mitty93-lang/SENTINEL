# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Export explicitly supplied disclosure milestones as RFC 5545 all-day events."""
import argparse
from datetime import date, datetime
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT = "SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
SCHEMA = "sentinel.disclosure-milestones.v1"
LIMIT = 2 * 1024 * 1024
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}", re.ASCII)
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
UTC = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")
TYPES = {"received":"Intake logged", "review":"Review checkpoint",
         "coordination":"Coordination checkpoint", "closure":"Closure checkpoint"}


def pairs(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def exact(value, fields):
    if not isinstance(value, dict) or value.keys() != fields:
        raise ValueError("unexpected or missing fields")


def token(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValueError("expected an opaque identifier using 1 to 80 ASCII characters")
    return value


def ical_date(s):
    if not isinstance(s, str) or not DATE.fullmatch(s):
        raise ValueError("date must use YYYY-MM-DD")
    return date.fromisoformat(s).isoformat().replace("-", "")


def ical_stamp(s):
    if not isinstance(s, str) or not UTC.fullmatch(s):
        raise ValueError("updated_at must use YYYY-MM-DDTHH:MM:SSZ")
    datetime.fromisoformat(s[:-1] + "+00:00")
    return s.replace("-", "").replace(":", "")


def fold(line):
    # Every generated content line is ASCII. Continuation whitespace counts.
    first, more = line[:75], line[75:]
    return [first]+[" "+more[i:i+74] for i in range(0,len(more),74)]


def render(data):
    exact(data, {"schema", "calendar_id", "milestones"})
    if data["schema"] != SCHEMA:
        raise ValueError("invalid milestones schema")
    calendar = token(data["calendar_id"])
    milestones = data["milestones"]
    if not isinstance(milestones, list) or not 1 <= len(milestones) <= 5000:
        raise ValueError("expected 1 to 5,000 milestones")
    rows = []
    seen = set()
    for row in milestones:
        exact(row, {"case_id","milestone_id","kind","date","updated_at","sequence"})
        case, ident, kind = (token(row[k]) for k in ("case_id","milestone_id","kind"))
        if kind not in TYPES:
            raise ValueError("unknown milestone kind")
        sequence = row["sequence"]
        if type(sequence) is not int or not 0 <= sequence <= 2147483647:
            raise ValueError("invalid nonnegative event sequence")
        day, stamp = ical_date(row["date"]), ical_stamp(row["updated_at"])
        if (case,ident) in seen:
            raise ValueError("duplicate case and milestone identity")
        seen.add((case,ident))
        material = json.dumps([calendar,case,ident],separators=(",",":"))
        uid = hashlib.sha256(material.encode("ascii")).hexdigest()+"@sentinel.invalid"
        rows.append((day,case,ident,kind,stamp,sequence,uid))
    out = ["BEGIN:VCALENDAR","VERSION:2.0","PRODID:-//Synthicsoft Labs LLC//SENTINEL//EN",
           "CALSCALE:GREGORIAN"]
    for day,case,ident,kind,stamp,sequence,uid in sorted(rows):
        out.extend(("BEGIN:VEVENT", "UID:"+uid, "DTSTAMP:"+stamp,
                    "DTSTART;VALUE=DATE:"+day, "SEQUENCE:"+str(sequence), "CLASS:PRIVATE",
                    "TRANSP:TRANSPARENT", f"SUMMARY:{TYPES[kind]} ({case})", "END:VEVENT"))
    out.append("END:VCALENDAR")
    return ("\r\n".join(fragment for line in out for fragment in fold(line))+"\r\n").encode("ascii")


def read(path):
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("input exceeds 2 MiB")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("milestones",type=Path)
    args=p.parse_args()
    try:
        ics=render(read(args.milestones))
    except (OSError,ValueError,RecursionError) as exc:
        print(f"SENTINEL: {type(exc).__name__}: {exc}",file=sys.stderr)
        return 2
    print(CREDIT,file=sys.stderr)
    sys.stdout.buffer.write(ics)
    return 0


if __name__=="__main__":
    raise SystemExit(main())
