# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review selected HTTP response headers in a pre-collected evidence packet."""
import argparse
from collections import defaultdict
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

NAMES={"strict-transport-security","x-content-type-options","referrer-policy","cache-control"}
REFERRERS={"no-referrer","same-origin","strict-origin","strict-origin-when-cross-origin"}
def integer(v,low,high):
    if type(v) is not int or not low<=v<=high:
        raise ValueError("Invalid bounded integer")
    return v
def hsts(value,depth):
    directives={}
    for item in value.split(";"):
        key,eq,val=item.strip().partition("=")
        key=key.strip()
        if not key or key in directives or not re.fullmatch("[a-z0-9_-]+",key):
            return "invalid_hsts"
        directives[key]=(bool(eq),val.strip())
    parsed=directives.get("max-age")
    if not parsed or not parsed[0] or not re.fullmatch(r"[0-9]{1,12}",parsed[1]):
        return "invalid_hsts"
    inc=directives.get("includesubdomains")
    if inc is not None and inc[0]:
        return "invalid_hsts"
    if int(parsed[1])<depth[0]:
        return "hsts_below_minimum"
    if depth[1] and inc is None:
        return "hsts_no_subdomains"
    return None
def audit(p):
    fields(p,"schema profiles captures")
    integer(p["schema"],1,1)
    if not isinstance(p["profiles"],list) or not 1<=len(p["profiles"])<=1000:
        raise ValueError("Expected 1 to 1000 profile rows")
    profiles={}
    for row in p["profiles"]:
        fields(row,"id min_hsts_seconds include_subdomains allowed_referrers no_store")
        uid=word(row["id"])
        n=integer(row["min_hsts_seconds"],1,315360000)
        allowed=row["allowed_referrers"]
        if uid in profiles or type(row["include_subdomains"]) is not bool or type(row["no_store"]) is not bool:
            raise ValueError("Repeated profile or invalid policy boolean")
        if not isinstance(allowed,list) or not 1<=len(allowed)<=4 or any(type(x) is not str or x not in REFERRERS for x in allowed) or len(set(allowed))!=len(allowed):
            raise ValueError("Expected unique supported referrer policies")
        profiles[uid]=(n,row["include_subdomains"],set(allowed),row["no_store"])
    found=set()
    ids=set()
    rows=[]
    if not isinstance(p["captures"],list) or len(p["captures"])>10000:
        raise ValueError("Expected up to 10000 captures")
    for cap in p["captures"]:
        fields(cap,"id profile scheme status headers")
        uid,profile=word(cap["id"]),word(cap["profile"])
        code=integer(cap["status"],100,599)
        if uid in ids or profile not in profiles or cap["scheme"] not in ("http","https"):
            raise ValueError("Repeated capture or unknown profile or scheme")
        ids.add(uid)
        headers=defaultdict(list)
        if not isinstance(cap["headers"],list) or len(cap["headers"])>32:
            raise ValueError("Expected at most 32 selected header lines")
        for line in cap["headers"]:
            if not isinstance(line,list) or len(line)!=2:
                raise ValueError("Expected [name,value] pairs")
            n,v=line
            if not isinstance(n,str) or n.lower() not in NAMES or not isinstance(v,str) or len(v)>1024 or not re.fullmatch(r"[ -~]+",v):
                raise ValueError("Unexpected header name or value")
            headers[n.lower()].append(v.strip().lower())
        errors=[]
        if cap["scheme"]!="https" or not 200<=code<300:
            errors.append("not_successful_https_evidence")
        else:
            found.add(profile)
            floor,children,allow,no_store=profiles[profile]
            required=("strict-transport-security","x-content-type-options","referrer-policy")
            for name in required+("cache-control",) if no_store else required:
                values=headers.get(name,[])
                reason=None
                if not values:
                    reason="missing"
                elif name!="cache-control" and len(values)!=1:
                    reason="multiple_header_lines"
                elif name=="strict-transport-security":
                    reason=hsts(values[0],(floor,children))
                elif name=="x-content-type-options" and values[0]!="nosniff":
                    reason="expected_nosniff"
                elif name=="referrer-policy" and values[0] not in allow:
                    reason="referrer_not_approved"
                elif name=="cache-control":
                    parts=[v.strip() for line in values for v in line.split(",")]
                    # This constrained evidence format has no quoted extensions.
                    if any(not re.fullmatch(r"[a-z0-9_-]+(?:=[a-z0-9_-]+)?",v) for v in parts):
                        reason="unsupported_cache_directive_format"
                    elif "no-store" not in parts or "public" in parts or any(v.startswith("no-store=") for v in parts):
                        reason="expected_no_store_without_public"
                if reason:errors.append(name+":"+reason)
        rows.append({"capture":uid,"profile":profile,"findings":errors})
    missing=sorted(profiles.keys()-found)
    return {"schema":1,"status":"review" if missing or any(r["findings"] for r in rows) else "match",
            "profiles_missing_successful_https_evidence":missing,"captures":sorted(rows,key=lambda r:r["capture"])}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        r=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("HeaderReceipt input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    r["input_sha256"]=digest
    print(json.dumps(r,indent=2,sort_keys=True))
    return int(r["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
