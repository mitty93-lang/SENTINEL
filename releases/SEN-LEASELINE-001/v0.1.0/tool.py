# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check saved cloud permission lease records and owner-approved ticket boundaries."""
import argparse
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
        return datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("Invalid UTC calendar time") from None

def records(value):
    if not isinstance(value,list) or len(value)>50000:
        raise ValueError("Expected up to 50000 records per array")
    return value

def identity(r):
    return tuple(word(r[k]) for k in ("subject","scope","role"))

def lookup(data):
    fields(data,"schema as_of max_duration_minutes warning_minutes tickets leases")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    now=time(data["as_of"])
    maxlen,warn=data["max_duration_minutes"],data["warning_minutes"]
    if type(maxlen) is not int or not 1<=maxlen<=43200 or type(warn) is not int or not 0<=warn<=maxlen:
        raise ValueError("Invalid duration or notification window")
    tickets={}
    for t in records(data["tickets"]):
        fields(t,"id subject scope role start end decided approver status")
        uid=word(t["id"])
        key=identity(t)
        a,b,d=time(t["start"]),time(t["end"]),time(t["decided"])
        owner=word(t["approver"])
        if a>=b or uid in tickets or t["status"] not in ("approved","revoked","denied"):
            raise ValueError("Malformed or repeated approval ticket")
        tickets[uid]=(key,a,b,d,owner,t["status"])
    seen=set()
    result=[]
    for l in records(data["leases"]):
        fields(l,"id ticket subject scope role start end state")
        uid=word(l["id"])
        key=identity(l)
        a,b=time(l["start"]),time(l["end"])
        state=l["state"]
        if state not in ("active","ended","scheduled") or a>=b or uid in seen:
            raise ValueError("Malformed or repeated lease")
        seen.add(uid)
        tid=word(l["ticket"])
        t=tickets.get(tid)
        issues=[]
        if not t:
            issues.append("missing_ticket")
        else:
            approved,first,last,decided,approver,tstate=t
            if tstate!="approved":
                issues.append("ticket_not_approved")
            if approver==key[0]:
                issues.append("self_approval")
            if decided>a or decided>now:
                issues.append("approval_after_start_or_cutoff")
            if approved!=key:
                issues.append("ticket_scope_role_or_subject_mismatch")
            if not first<=a<b<=last:
                issues.append("outside_approved_window")
        if (b-a).total_seconds()>maxlen*60:
            issues.append("lease_too_long")
        if state=="active":
            if now<a:
                issues.append("active_before_start")
            elif now>=b:
                issues.append("active_after_end")
            elif (b-now).total_seconds()<=warn*60:
                issues.append("expires_soon")
        elif state=="scheduled" and now>=a:
            issues.append("schedule_not_reconciled")
        elif state=="ended" and now<a:
            issues.append("ended_before_start")
        result.append({"lease":uid,"ticket":tid,"state":state,"findings":issues})
    if not result:
        raise ValueError("No lease records included")
    return {"schema":1,"as_of":data["as_of"],"status":"review" if any(r["findings"] for r in result) else "match",
            "leases":sorted(result,key=lambda r:r["lease"])}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        r=lookup(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("LeaseLine input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["status"]!="match")
if __name__=="__main__":
    sys.exit(main())
