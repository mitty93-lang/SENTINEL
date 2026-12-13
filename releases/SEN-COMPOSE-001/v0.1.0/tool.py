# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC
"""Inventory declared hardening settings from an offline Compose JSON export."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC — https://github.com/mitty93-lang/SENTINEL"
MAX=8*1024*1024
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}")
RULES={
 "privileged":("priority","Declares privileged mode."),
 "host_namespace":("priority","Shares at least one declared host namespace."),
 "capabilities_added":("review","Declares added capabilities."),
 "root_user":("review","Declares root or numeric user 0."),
 "user_from_image":("review","No user override; inspect the image default."),
 "rootfs_not_read_only":("review","Read-only root filesystem not explicitly enabled."),
 "writable_bind":("review","Declares at least one writable host bind."),
 "security_profiles_unconfined":("review","Declares an unconfined isolation profile."),
 "privilege_growth_not_disabled":("review","No explicit no-new-privileges setting.")
}


def unique(items):
    result={}
    for k,v in items:
        if k in result:raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def source(p):
    p=Path(p)
    if not stat.S_ISREG(p.lstat().st_mode):raise ValueError("expected regular non-symlink input")
    fd=os.open(p,os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0))
    with os.fdopen(fd,"rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):raise ValueError("expected regular input")
        b=f.read(MAX+1)
    if len(b)>MAX:raise ValueError("input exceeds 8 MiB")
    return json.loads(b,object_pairs_hook=unique),hashlib.sha256(b).hexdigest()


def value(row,k,t,default):
    x=row.get(k,default)
    if type(x) is not t:raise ValueError(f"expected {t.__name__} for {k}")
    return x


def string_array(row,k):
    values=value(row,k,list,[])
    if len(values)>256 or any(type(s) is not str or len(s)>256 for s in values):
        raise ValueError(f"expected bounded string list for {k}")
    return values


def assess(doc):
    if type(doc) is not dict or type(doc.get("services")) is not dict or not 1<=len(doc["services"])<=3000:
        raise ValueError("expected 1 to 3000 normalized Compose services")
    report=[]
    for name,row in sorted(doc["services"].items()):
        if not NAME.fullmatch(name) or type(row) is not dict:raise ValueError("invalid service")
        flags=[]
        def mark(k,*pointers):
            level,s=RULES[k];flags.append(dict(rule=k,level=level,summary=s,fields=list(pointers)))
        if value(row,"privileged",bool,False):mark("privileged","privileged")
        host=[k for k in ("network_mode","pid","ipc","uts") if value(row,k,str,"").lower()=="host"]
        if host:mark("host_namespace",*host)
        if string_array(row,"cap_add"):mark("capabilities_added","cap_add")
        user=value(row,"user",str,"")
        u=user.partition(":")[0]
        user_mode="image_default" if not u else "root" if u=="root" or u.isascii() and u.isdigit() and not u.strip("0") else "explicit_other"
        if user_mode=="root":mark("root_user","user")
        if user_mode=="image_default":mark("user_from_image","user")
        rootfs=value(row,"read_only",bool,False)
        if not rootfs:mark("rootfs_not_read_only","read_only")
        bind=0; volumes=value(row,"volumes",list,[])
        if len(volumes)>512:raise ValueError("expected at most 512 mounts per service")
        for v in volumes:
            if type(v) is not dict:raise ValueError("mounts must use normalized long syntax; export via docker compose config --format json")
            kind=value(v,"type",str,"")
            if not kind:raise ValueError("mount is missing a type")
            ro=value(v,"read_only",bool,False)
            if kind=="bind" and not ro:bind+=1
        if bind:mark("writable_bind","volumes[].type","volumes[].read_only")
        opts={s.strip().lower().replace(":","=",1) for s in string_array(row,"security_opt")}
        if opts&{"seccomp=unconfined","apparmor=unconfined","label=disable"}:
            mark("security_profiles_unconfined","security_opt")
        nnp=bool(opts&{"no-new-privileges","no-new-privileges=true"}) and "no-new-privileges=false" not in opts
        if not nnp:mark("privilege_growth_not_disabled","security_opt")
        report.append(dict(service=name,declared_user_mode=user_mode,read_only_rootfs=rootfs,
            no_new_privileges=nnp,writable_bind_count=bind,findings=flags))
    counts={k:sum(f["level"]==k for r in report for f in r["findings"]) for k in ("priority","review")}
    return dict(schema_version=1,services=report,counts=counts,
                services_with_findings=sum(bool(r["findings"]) for r in report))


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("export");p.add_argument("--format",choices=("json","csv"),default="json")
    p.add_argument("--fail-on-priority",action="store_true")
    a=p.parse_args()
    try:
        d,h=source(a.export);r=assess(d);r["export_sha256"]=h
    except (OSError,ValueError,TypeError,RecursionError) as e:
        p.exit(2,f"{e}\n")
    if a.format=="json":
        print(json.dumps(r,ensure_ascii=False,sort_keys=True,indent=2))
    else:
        w=csv.writer(sys.stdout,lineterminator="\n")
        w.writerow(("service","level","rule","fields","summary","export_sha256"))
        for row in r["services"]:
            for f in row["findings"]:
                w.writerow((row["service"],f["level"],f["rule"],";".join(f["fields"]),f["summary"],h))
    return 3 if a.fail_on_priority and r["counts"]["priority"] else 0


if __name__=="__main__":
    raise SystemExit(main())
