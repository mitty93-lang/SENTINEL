# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review saved measured-boot evidence summaries against local approval profiles."""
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
        raise ValueError("Invalid identifier or currency code")
    return value

def time(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value):
        raise ValueError("Time must be YYYY-MM-DDTHH:MM:SSZ")
    try:
        parsed=datetime.strptime(value,"%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        raise ValueError("Invalid UTC calendar time") from None
    return parsed

def entries(obj, maximum=2000):
    if not isinstance(obj,list) or not 1<=len(obj)<=maximum:
        raise ValueError("Invalid record list size")
    return obj

def check_schema(value):
    if type(value) is not int or value!=1:
        raise ValueError("Expected schema 1")

def hex_digest(value):
    return word(value,r"[0-9a-f]{64}")

def pcr_map(values, expected):
    if not isinstance(values,dict) or len(values)>24:
        raise ValueError("Expected a mapping of PCR indices")
    for key,value in values.items():
        word(key,r"(?:[0-9]|1[0-9]|2[0-3])")
        if expected:
            approved=entries(value,16)
            if len({hex_digest(x) for x in approved})!=len(approved):
                raise ValueError("Duplicate approved measurement")
        else:
            hex_digest(value)
    return values

def token_list(values):
    result={word(x) for x in entries(values,32)}
    if len(result)!=len(values):
        raise ValueError("Duplicate verifier in profile")
    return result

def review(policy, batch):
    fields(policy,"schema max_age_seconds profiles assets")
    check_schema(policy["schema"])
    age=policy["max_age_seconds"]
    if type(age) is not int or not 1<=age<=604800:
        raise ValueError("Age limit must be 1 to 604800 seconds")
    fields(batch,"schema as_of evidence")
    check_schema(batch["schema"])
    at=time(batch["as_of"])
    profiles={}
    for p in entries(policy["profiles"],128):
        fields(p,"id verifiers approved_sha256_pcrs secure_boot")
        pid=word(p["id"])
        if pid in profiles or type(p["secure_boot"]) is not bool:
            raise ValueError("Repeated profile or invalid Secure Boot expectation")
        if not pcr_map(p["approved_sha256_pcrs"],True):
            raise ValueError("Profile must require at least one PCR")
        profiles[pid]=(token_list(p["verifiers"]),p["approved_sha256_pcrs"],p["secure_boot"])
    fleet={}
    for a in entries(policy["assets"]):
        fields(a,"asset profile")
        name,pid=word(a["asset"]),word(a["profile"])
        if name in fleet or pid not in profiles:
            raise ValueError("Repeated asset or unknown profile")
        fleet[name]=pid
    observations={}
    seen_ids=set()
    for e in entries(batch["evidence"]) if batch["evidence"]!=[] else []:
        fields(e,"asset receipt observed_at verifier outcome secure_boot sha256_pcrs")
        name,receipt=word(e["asset"]),word(e["receipt"])
        if name not in fleet or name in observations or receipt in seen_ids:
            raise ValueError("Unassigned asset or repeated evidence identifier")
        seen_ids.add(receipt)
        if e["outcome"] not in ("verified","rejected","not_checked") or type(e["secure_boot"]) is not bool:
            raise ValueError("Invalid verifier outcome or Secure Boot value")
        word(e["verifier"])
        time(e["observed_at"])
        pcr_map(e["sha256_pcrs"],False)
        observations[name]=e
    summary=[]
    for asset,pid in sorted(fleet.items()):
        trusted,pcrs,secure=profiles[pid]
        findings=[]
        e=observations.get(asset)
        if e is None:
            findings.append({"code":"missing_evidence"})
        else:
            seconds=(at-time(e["observed_at"])).total_seconds()
            if seconds<0:
                findings.append({"code":"after_cutoff"})
            elif seconds>age:
                findings.append({"code":"stale"})
            if e["verifier"] not in trusted:
                findings.append({"code":"unapproved_verifier"})
            if e["outcome"]!="verified":
                findings.append({"code":"upstream_not_verified"})
            if e["secure_boot"]!=secure:
                findings.append({"code":"secure_boot_mismatch"})
            for idx,allowed in sorted(pcrs.items(),key=lambda pair:int(pair[0])):
                observed=e["sha256_pcrs"].get(idx)
                if observed is None:
                    findings.append({"code":"pcr_missing","index":int(idx)})
                elif observed not in allowed:
                    findings.append({"code":"pcr_mismatch","index":int(idx)})
        summary.append({"asset":asset,"profile":pid,"receipt":e["receipt"] if e else None,
                        "status":"review" if findings else "match","findings":findings})
    return {"schema":1,"as_of":batch["as_of"],"assets":summary,"status":"review" if any(s["findings"] for s in summary) else "match"}

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path)
    p.add_argument("batch",type=Path)
    args=p.parse_args()
    try:
        policy,ph=read(args.policy)
        evidence,eh=read(args.batch)
        output=review(policy,evidence)
    except (OSError,ValueError,RecursionError) as e:
        print("TrustParcel input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    output["input_sha256"]={"policy":ph,"batch":eh}
    print(json.dumps(output,indent=2,sort_keys=True))
    return int(output["status"]!="match")
if __name__=="__main__":
    sys.exit(main())
