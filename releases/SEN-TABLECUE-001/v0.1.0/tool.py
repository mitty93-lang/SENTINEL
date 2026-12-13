# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Plan dependency-aware cue timing for a benign tabletop agenda."""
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

from heapq import heappop,heappush
def integer(value,lo,hi):
    if type(value) is not int or not lo<=value<=hi:
        raise ValueError("Invalid duration or window bound")
    return value
def audit(packet):
    fields(packet,"schema window_minutes cues")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    horizon=integer(packet["window_minutes"],1,100000)
    cues=packet["cues"]
    if not isinstance(cues,list) or not 1<=len(cues)<=10000:
        raise ValueError("Expected 1–10000 cue records")
    definitions={}
    for r in cues:
        fields(r,"id duration after not_before due_by")
        uid=word(r["id"]); dur=integer(r["duration"],1,480)
        prereq=r["after"]
        if not isinstance(prereq,list) or len(prereq)>64:
            raise ValueError("Invalid prerequisite list")
        deps={word(x) for x in prereq}
        if uid in definitions or uid in deps or len(deps)!=len(prereq):
            raise ValueError("Duplicate cue or invalid dependency")
        not_before=integer(r["not_before"],0,horizon)
        deadline=horizon if r["due_by"] is None else integer(r["due_by"],0,horizon)
        definitions[uid]=(dur,deps,not_before,deadline)
    followers=defaultdict(list); incoming={}
    start={k:v[2] for k,v in definitions.items()}
    latest={k:v[3]-v[0] for k,v in definitions.items()}
    ready=[]
    for uid,(_,deps,_,_) in definitions.items():
        incoming[uid]=len(deps)
        if not deps:
            heappush(ready,uid)
        for before in deps:
            if before not in definitions:
                raise ValueError("Unknown prerequisite cue")
            followers[before].append(uid)
    order=[]
    while ready:
        k=heappop(ready); order.append(k); finish=start[k]+definitions[k][0]
        for nxt in followers[k]:
            start[nxt]=max(start[nxt],finish)
            incoming[nxt]-=1
            if incoming[nxt]==0:
                heappush(ready,nxt)
    if len(order)!=len(definitions):
        raise ValueError("Cue dependency cycle")
    for k in reversed(order):
        for nxt in followers[k]:
            latest[k]=min(latest[k],latest[nxt]-definitions[k][0])
    output=[]
    for k in order:
        finish=start[k]+definitions[k][0]
        output.append(dict(id=k,earliest_start=start[k],latest_start=latest[k],earliest_end=finish,
                           slack_minutes=latest[k]-start[k],due_by=definitions[k][3],
                           needs_review=start[k]>latest[k]))
    output.sort(key=lambda r:(r["earliest_start"],r["id"]))
    return dict(window_minutes=horizon,minimum_elapsed_minutes=max(r["earliest_end"] for r in output),
                cues=output,needs_review=sum(r["needs_review"] for r in output))

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("agenda",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(a.agenda); result=audit(data)
    except (OSError,ValueError,RecursionError) as exc:
        print(f"Invalid agenda: {exc}",file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))
if __name__=="__main__":
    sys.exit(main())
