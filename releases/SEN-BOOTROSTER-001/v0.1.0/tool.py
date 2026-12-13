# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review a boot configuration export without touching firmware."""
import argparse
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

def boolean(v):
    if type(v) is not bool:
        raise ValueError("Expected boolean")
    return v
def listing(v,n):
    if not isinstance(v,list) or len(v)>n:
        raise ValueError("Invalid list length")
    return v
def unique(v,n):
    out=[word(x) for x in listing(v,n)]
    if len(set(out))!=len(out):
        raise ValueError("Repeated boot option alias")
    return out
def review(data):
    fields(data,"schema policy systems")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    p=data["policy"]
    fields(p,"primary allowed_recovery require_secure_boot")
    primary=word(p["primary"])
    recovery=set(unique(p["allowed_recovery"],32))
    if primary in recovery:
        raise ValueError("Primary boot alias must differ from recovery aliases")
    secure=boolean(p["require_secure_boot"])
    rows=[]
    seen=set()
    for s in listing(data["systems"],2000):
        fields(s,"id secure_boot options order next")
        uid=word(s["id"])
        if uid in seen:
            raise ValueError("Repeated system alias")
        seen.add(uid)
        secure_boot=boolean(s["secure_boot"])
        options={}
        for row in listing(s["options"],128):
            fields(row,"id kind enabled")
            alias=word(row["id"])
            kind=row["kind"]
            if alias in options or kind not in ("local","removable","network","unknown"):
                raise ValueError("Duplicated boot option or unknown kind")
            options[alias]=(kind,boolean(row["enabled"]))
        order=unique(s["order"],128)
        nxt=word(s["next"]) if s["next"] is not None else None
        if not set(order)<=options.keys() or (nxt is not None and nxt not in options):
            raise ValueError("Boot order or BootNext references a missing option")
        findings=[]
        if secure and not secure_boot:
            findings.append({"code":"secure_boot_off"})
        if primary not in options or options[primary]!=("local",True):
            findings.append({"code":"primary_not_enabled_local"})
        active=[alias for alias in order if options[alias][1]]
        if not active or active[0]!=primary:
            findings.append({"code":"primary_not_first_enabled"})
        allowed=recovery|{primary}
        for alias in sorted(options):
            kind,enabled=options[alias]
            if enabled and (kind!="local" or alias not in allowed):
                findings.append({"code":"unapproved_enabled_option","option":alias})
        if nxt is not None and (nxt not in allowed or options[nxt]!=("local",True)):
            findings.append({"code":"unapproved_boot_next","option":nxt})
        rows.append({"system":uid,"findings":findings})
    if not rows:
        raise ValueError("Expected at least one system record")
    return {"schema":1,"status":"review" if any(r["findings"] for r in rows) else "match",
            "systems":sorted(rows,key=lambda r:r["system"])}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        r=review(packet)
    except (OSError,ValueError,RecursionError) as err:
        print("BootRoster rejected input: "+(str(err) if type(err) is ValueError else type(err).__name__),file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
