# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Audit a proposed defensive assessment agenda without modifying calendars."""
import argparse
from collections import defaultdict
from datetime import datetime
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

def time(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value):
        raise ValueError("Time must be YYYY-MM-DDTHH:MM:SSZ")
    try:
        datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("Invalid UTC calendar time") from None
    return value

def records(value):
    if not isinstance(value,list) or len(value)>50000:
        raise ValueError("Expected up to 50000 records per array")
    return value

def span(value):
    if not isinstance(value,list) or len(value)!=2:
        raise ValueError("Time window needs a start and end")
    start,end=map(time,value)
    if start>=end:
        raise ValueError("Time windows must have positive length")
    return start,end

def tokens(values):
    if not isinstance(values,list) or len(values)>64:
        raise ValueError("Expected at most 64 identifiers")
    distinct={word(x) for x in values}
    if len(distinct)!=len(values):
        raise ValueError("Duplicate identifier in list")
    return distinct

def audit(packet):
    fields(packet,"schema window people work agenda")
    if type(packet["schema"]) is not int or packet["schema"]!=1:
        raise ValueError("Expected schema 1")
    starts,ends=span(packet["window"])
    people={}
    for r in records(packet["people"]):
        fields(r,"id skills availability")
        pid=word(r["id"])
        if pid in people or not isinstance(r["availability"],list) or len(r["availability"])>128:
            raise ValueError("Duplicate person or invalid availability")
        windows=[]
        for a,b in sorted(span(x) for x in r["availability"]):
            if windows and a<=windows[-1][1]:
                windows[-1]=(windows[-1][0],max(windows[-1][1],b))
            else:
                windows.append((a,b))
        people[pid]=(tokens(r["skills"]),windows)
    work={}
    for w in records(packet["work"]):
        fields(w,"id skills prerequisites")
        wid=word(w["id"])
        if wid in work:
            raise ValueError("Duplicate work item")
        work[wid]=(tokens(w["skills"]),tokens(w["prerequisites"]))
    if not work or not people or max(len(work),len(people))>2000:
        raise ValueError("Expected up to 2000 work items and people, with at least one of each")
    follow=defaultdict(list)
    pending={}
    for wid,(_,deps) in work.items():
        if not deps<=work.keys():
            raise ValueError("Unknown prerequisite")
        pending[wid]=len(deps)
        for dep in deps:
            follow[dep].append(wid)
    queue=[wid for wid in work if not pending[wid]]
    for completed in queue:
        for other in follow[completed]:
            pending[other]-=1
            if not pending[other]:
                queue.append(other)
    if len(queue)!=len(work):
        raise ValueError("Prerequisite cycle")
    agenda={}
    by_person=defaultdict(list)
    for r in records(packet["agenda"]):
        fields(r,"work person slot")
        wid,pid=word(r["work"]),word(r["person"])
        if wid not in work or pid not in people or wid in agenda:
            raise ValueError("Unknown assignment or duplicate work slot")
        a,b=span(r["slot"])
        agenda[wid]=(a,b,pid)
        by_person[pid].append((a,b,wid))
    overlap=set()
    for assignments in by_person.values():
        latest=None
        for a,b,wid in sorted(assignments):
            if latest and a<latest[0]:
                overlap.update((wid,latest[1]))
            if latest is None or b>latest[0]:
                latest=(b,wid)
    rows=[]
    for wid,(needs,deps) in sorted(work.items()):
        issues=[]
        if wid not in agenda:
            issues.append({"code":"unscheduled"})
        else:
            a,b,pid=agenda[wid]
            skills,available=people[pid]
            if not starts<=a<b<=ends:
                issues.append({"code":"outside_engagement"})
            if not any(x<=a<b<=y for x,y in available):
                issues.append({"code":"outside_availability"})
            if needs-skills:
                issues.append({"code":"missing_skills","skills":sorted(needs-skills)})
            if wid in overlap:
                issues.append({"code":"overlapping_assignment"})
            for dep in sorted(deps):
                if dep not in agenda:
                    issues.append({"code":"prerequisite_unscheduled","work":dep})
                elif agenda[dep][1]>a:
                    issues.append({"code":"prerequisite_not_finished","work":dep})
        rows.append({"work":wid,"findings":issues})
    return {"schema":1,"status":"review" if any(x["findings"] for x in rows) else "pass","work":rows}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        report=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("ReviewSlot input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]!="pass")
if __name__=="__main__":
    sys.exit(main())
