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
    import base64
    import subprocess
    from datetime import datetime, timezone
    fields(data,"schema as_of_utc minimum_days certificates")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    t=datetime.fromisoformat(word(data["as_of_utc"],r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z").replace("Z","+00:00"))
    floor=data["minimum_days"]
    if type(floor) is not int or not 0<=floor<=3650: raise ValueError("Invalid renewal threshold")
    certs=collection(data["certificates"])
    if len(certs)>50: raise ValueError("Too many certificates")
    out={}
    for r in certs:
        fields(r,"label public_pem")
        k=word(r["label"]); pem=r["public_pem"]
        if k in out or not isinstance(pem,str) or len(pem)>32768: raise ValueError("Duplicate label or oversized PEM")
        match=re.fullmatch(r"-----BEGIN CERTIFICATE-----\r?\n([A-Za-z0-9+/=\r\n]+)-----END CERTIFICATE-----\r?\n?",pem)
        if not match: raise ValueError("Expected exactly one CERTIFICATE PEM block")
        raw=base64.b64decode("".join(match.group(1).split()),validate=True)
        try:
            response=subprocess.run(["openssl","x509","-inform","DER","-noout","-dates"],input=raw,capture_output=True,timeout=3,check=True,env={**os.environ,"LC_ALL":"C"})
        except (OSError,subprocess.SubprocessError) as e: raise ValueError("OpenSSL could not read certificate dates") from e
        dates={}
        for ln in response.stdout.decode("ascii").splitlines():
            name,val=ln.split("=",1)
            dates[name]=datetime.strptime(val,"%b %d %H:%M:%S %Y GMT").replace(tzinfo=timezone.utc)
        if set(dates)!={"notBefore","notAfter"} or dates["notAfter"]<dates["notBefore"]: raise ValueError("Invalid validity interval")
        seconds=int((dates["notAfter"]-t).total_seconds())
        issues=[]
        if t<dates["notBefore"]: issues.append("not_yet_valid")
        if seconds<0: issues.append("expired")
        elif seconds<floor*86400: issues.append("renewal_window")
        out[k]={"state":"review" if issues else "ready","issues":issues,"sha256":sha256(raw).hexdigest(),"seconds_until_expiry":seconds,"not_before":dates["notBefore"].isoformat(),"not_after":dates["notAfter"].isoformat()}
    return out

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
