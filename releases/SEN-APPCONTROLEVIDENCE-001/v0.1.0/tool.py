# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Analyze declared control coverage from saved records."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
LIMIT = 8 * 1024 * 1024


def pairs(obj):
    data = {}
    for k,v in obj:
        if k in data:
            raise ValueError("Duplicate JSON field")
        data[k] = v
    return data

def read(path):
    fd = os.open(path, os.O_RDONLY | getattr(os,"O_NONBLOCK",0) | getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("Input must be a regular file")
        raw = file.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Input exceeds 8 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs), sha256(raw).hexdigest()

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

def day(value):
    value=word(value,r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    return date.fromisoformat(value)

def collection(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=20000: raise ValueError()
    return rows

def audit(data):
    from xml.etree import ElementTree as ET
    from datetime import datetime
    fields(data,"events_xml policy")
    p=data["policy"]
    fields(p,"begin_utc end_utc minimum_blocks maximum_audits")
    def stamp(x):
        return datetime.fromisoformat(word(x,r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,7})?Z").replace("Z","+00:00"))
    begin,end=stamp(p["begin_utc"]),stamp(p["end_utc"])
    limits=[p[x] for x in ("minimum_blocks","maximum_audits")]
    if begin>=end or any(type(x) is not int or not 0<=x<=20000 for x in limits): raise ValueError("Invalid report policy")
    s=data["events_xml"]
    if not isinstance(s,str) or len(s)>2*1024*1024 or "<!" in s: raise ValueError("Expected bounded journal XML")
    try: root=ET.fromstring(s)
    except ET.ParseError as e: raise ValueError("Invalid event XML") from e
    ns="{http://schemas.microsoft.com/win/2004/08/events/event}"
    events=[root] if root.tag==ns+"Event" else list(root) if root.tag in ("Events",ns+"Events") else None
    if events is None or len(events)>20000: raise ValueError("Expected Event or Events")
    audits=blocks=ignored=outside=0; seen=set()
    for ev in events:
        if ev.tag!=ns+"Event": raise ValueError("Unexpected wrapper entry")
        systems=ev.findall(ns+"System")
        if len(systems)!=1: raise ValueError("Expected one System element")
        sy=systems[0]
        provider=sy.find(ns+"Provider")
        if provider is None or provider.get("Name")!="Microsoft-Windows-CodeIntegrity" or sy.findtext(ns+"Channel")!="Microsoft-Windows-CodeIntegrity/Operational": raise ValueError("Expected CodeIntegrity/Operational only")
        eid=word(sy.findtext(ns+"EventID"),r"[0-9]{1,6}")
        record=word(sy.findtext(ns+"EventRecordID"),r"[0-9]{1,20}")
        if record in seen: raise ValueError("Duplicate event record")
        seen.add(record)
        when=sy.find(ns+"TimeCreated")
        if when is None: raise ValueError("Missing event time")
        t=stamp(when.get("SystemTime"))
        if not begin<=t<end: outside+=1
        elif eid=="3076": audits+=1
        elif eid=="3077": blocks+=1
        else: ignored+=1
    issues=[]
    if blocks<limits[0]: issues.append("under_minimum_enforced_events")
    if audits>limits[1]: issues.append("above_maximum_audit_events")
    return {"window":{"state":"review" if issues else "ready","issues":issues,"audit_only":audits,"enforced":blocks,"other_event_ids":ignored,"outside_window":outside}}

def main():
    parser=argparse.ArgumentParser(description="Compare administrative application access declarations with approved operation rules.")
    parser.add_argument("packet",type=Path); args=parser.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(args.packet); rows=audit(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid packet",file=sys.stderr); return 2
    n=sum(x["state"]!="ready" for x in rows.values())
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=n),sort_keys=True))
    return int(bool(n))
if __name__=="__main__": sys.exit(main())
