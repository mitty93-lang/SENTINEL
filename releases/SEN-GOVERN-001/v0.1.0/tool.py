# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""TabletopClear: validate governance declarations before a fictional exercise."""
import argparse
from datetime import datetime, timezone, timedelta
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
CAP=512*1024
ID=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}",re.ASCII)
TIME=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:Z|[+-][0-9]{2}:[0-9]{2})",re.ASCII)
ROLES=("facilitator","observer","stop_owner")
FLAGS=("explicit_fiction_notice","stop_available","no_real_systems","no_external_contact")


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("Duplicate JSON key.")
        out[k]=v
    return out


def obj(value,fields):
    if type(value) is not dict or set(value)!=set(fields):
        raise ValueError("Expected exact object fields: "+", ".join(fields))
    return value


def token(v):
    if not isinstance(v,str) or not ID.fullmatch(v):
        raise ValueError("Use opaque participant and exercise IDs.")
    return v.lower()


def stamp(v):
    if not isinstance(v,str) or not TIME.fullmatch(v):
        raise ValueError("Provide a whole-second timestamp with an explicit offset.")
    try:
        return datetime.fromisoformat(v.replace("Z","+00:00")).astimezone(timezone.utc)
    except (ValueError,OverflowError) as e:
        raise ValueError("Invalid timestamp.") from e


def audit(raw):
    if len(raw)>CAP:
        raise ValueError("Plan exceeds 512 KiB.")
    d=obj(json.loads(raw.decode("utf-8"),object_pairs_hook=unique),
          ("id","start","end","roles","controls","retention_days","participants"))
    e=token(d["id"]);start,end=stamp(d["start"]),stamp(d["end"])
    if not start<end or end-start>timedelta(days=1):
        raise ValueError("Exercise duration must be positive and at most 24 hours.")
    role_ids={k:token(v) for k,v in obj(d["roles"],ROLES).items()}
    control=obj(d["controls"],FLAGS)
    if not all(type(v) is bool for v in control.values()):
        raise ValueError("Control declarations must be booleans.")
    retention=d["retention_days"]
    if type(retention) is not int or not 0<=retention<=36500:
        raise ValueError("Invalid retention duration.")
    p=d["participants"]
    if type(p) is not list or not 1<=len(p)<=1000:
        raise ValueError("Provide 1–1000 opaque participant declarations.")
    roster=set()
    declines=missing=late=expires=0
    for row in p:
        obj(row,("id","decision","recorded_at","valid_through"))
        k=token(row["id"]);decision=row["decision"]
        if k in roster or decision not in ("consented","declined","pending"):
            raise ValueError("Duplicate participant or invalid consent decision.")
        roster.add(k)
        if decision=="pending":
            if row["recorded_at"] is not None or row["valid_through"] is not None:
                raise ValueError("Pending participant dates must be null.")
            missing+=1
            continue
        at=stamp(row["recorded_at"])
        if decision=="declined":
            if row["valid_through"] is not None:
                raise ValueError("A declined decision has no expiration date.")
            declines+=1
            continue
        through=stamp(row["valid_through"])
        if through<at:
            raise ValueError("Consent expiration precedes the decision.")
        if at>=start:
            late+=1
        if through<end:
            expires+=1
    issues=[]
    def add(code,count=1):
        if count:
            issues.append({"code":code,"count":count})
    add("role_overlap",len(ROLES)-len(set(role_ids.values())))
    add("roles_outside_roster",len(set(role_ids.values())-roster))
    for key in FLAGS:
        add(key+"_not_declared",int(not control[key]))
    add("retention_exceeds_30_days",int(retention>30))
    add("consent_declined",declines)
    add("consent_pending",missing)
    add("consent_not_before_start",late)
    add("consent_expires_during_exercise",expires)
    return {"exercise":e,"ready":not issues,"issues":issues,"participants":len(roster),
            "retention_days":retention,"plan_sha256":hashlib.sha256(raw).hexdigest(),"attribution":CREDIT}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    a=p.parse_args()
    try:
        with a.packet.open("rb") as f:
            report=audit(f.read(CAP+1))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"tabletopclear: {e}\n")
    print(json.dumps(report,sort_keys=True,indent=2))
    return int(not report["ready"])


if __name__=="__main__":
    sys.exit(main())
