# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Review declared classroom VM isolation, snapshots and host budgets."""
import argparse
from collections import defaultdict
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

def integer(n,low,high):
    if type(n) is not int or not low<=n<=high:
        raise ValueError("Invalid bounded resource or age integer")
    return n
def rows(x):
    if not isinstance(x,list) or not 1<=len(x)<=10000:
        raise ValueError("Expected 1 to 10000 rows")
    return x
def audit(packet):
    fields(packet,"schema as_of max_snapshot_age_days hosts guests")
    integer(packet["schema"],1,1)
    cutoff=day(packet["as_of"])
    age=integer(packet["max_snapshot_age_days"],0,366)
    hosts={}
    for h in rows(packet["hosts"]):
        fields(h,"id vm_cpu_budget vm_memory_mib_budget")
        k=word(h["id"])
        if k in hosts:
            raise ValueError("Repeated host ID")
        hosts[k]=(integer(h["vm_cpu_budget"],1,1024),integer(h["vm_memory_mib_budget"],128,16777216))
    guests={}
    use=defaultdict(lambda:[0,0])
    for g in rows(packet["guests"]):
        fields(g,"id host vcpus memory_mib network shared_folders clipboard snapshot")
        uid,host=word(g["id"]),word(g["host"])
        if uid in guests or host not in hosts:
            raise ValueError("Repeated guest ID or unknown host")
        net=g["network"]
        if net not in ("offline","internal","nat","bridged","unknown"):
            raise ValueError("Invalid network type")
        if any(type(g[k]) is not bool for k in ("shared_folders","clipboard")):
            raise ValueError("Sharing values must be boolean")
        cpu=integer(g["vcpus"],1,1024)
        mem=integer(g["memory_mib"],128,16777216)
        use[host][0]+=cpu
        use[host][1]+=mem
        findings=[]
        if net!="offline": findings.append("network_not_disabled")
        if g["shared_folders"]:findings.append("host_folder_sharing")
        if g["clipboard"]:findings.append("clipboard_sharing")
        snapshot=g["snapshot"]
        if snapshot is None:
            findings.append("no_baseline_snapshot_record")
        else:
            fields(snapshot,"date receipt")
            stamp=day(snapshot["date"])
            word(snapshot["receipt"])
            if stamp>cutoff:
                findings.append("snapshot_after_cutoff")
            elif (cutoff-stamp).days>age:
                findings.append("old_baseline_snapshot")
        guests[uid]={"guest":uid,"host":host,"findings":findings}
    summary=[]
    for host,budget in sorted(hosts.items()):
        cpu,mem=use[host]
        issues=[]
        if cpu>budget[0]:issues.append("vcpu_budget_exceeded")
        if mem>budget[1]:issues.append("memory_budget_exceeded")
        summary.append({"host":host,"vm_vcpus":cpu,"vm_memory_mib":mem,"findings":issues})
    checked=list(v for k,v in sorted(guests.items()))
    return {"schema":1,"as_of":packet["as_of"],"status":"review" if any(x["findings"] for x in checked+summary) else "match",
            "hosts":summary,"guests":checked}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        data,digest=read(args.packet)
        report=audit(data)
    except (OSError,ValueError,RecursionError) as e:
        print("LabBounds input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]=digest
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
