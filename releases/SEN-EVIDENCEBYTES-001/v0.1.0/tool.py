# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""EvidenceQuorum: check independent sign-offs on exact evidence revisions."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}",re.ASCII)
HASH=re.compile(r"[a-f0-9]{64}",re.ASCII)
TIME=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:Z|[+-][0-9]{2}:[0-9]{2})",re.ASCII)
CAP=2*1024*1024


def obj(d,fields):
    if type(d) is not dict or set(d)!=set(fields.split()):
        raise ValueError("Expected exactly these fields: "+fields)
    return d


def verify_pattern(p,v):
    if not isinstance(v,str) or not p.fullmatch(v):
        raise ValueError("Invalid identifier, SHA-256 or timestamp.")
    return v


def stamp(s):
    verify_pattern(TIME,s)
    try:
        return datetime.fromisoformat(s.replace("Z","+00:00")).astimezone(timezone.utc)
    except (OverflowError,ValueError) as e:
        raise ValueError("Invalid timestamp.") from e


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON key.")
        d[k]=v
    return d


def arr(a,limit,required=False):
    if type(a) is not list or len(a)>limit or (required and not a):
        raise ValueError("Array size is not allowed.")
    return a


def id_set(a,maximum,required=False):
    values=[verify_pattern(KEY,x).lower() for x in arr(a,maximum,required)]
    if len(set(values)) != len(values):
        raise ValueError("Case-insensitive duplicate ID.")
    return set(values)


def audit(raw):
    if len(raw)>CAP:
        raise ValueError("Input exceeds 2 MiB.")
    case=obj(json.loads(raw.decode("utf-8"),object_pairs_hook=unique),"assessment as_of reviewers evidence reviews")
    name=verify_pattern(KEY,case["assessment"])
    at=stamp(case["as_of"])
    authorized=id_set(case["reviewers"],500,True)
    evidence={}
    for e in arr(case["evidence"],500,True):
        obj(e,"id authors sha256 ready_at quorum")
        k=verify_pattern(KEY,e["id"]).lower()
        sha=verify_pattern(HASH,e["sha256"])
        ready=stamp(e["ready_at"])
        n=e["quorum"]
        if k in evidence or ready>at or type(n) is not int or not 1<=n<=10:
            raise ValueError("Duplicate evidence, future ready_at or invalid quorum.")
        evidence[k]=(sha,ready,id_set(e["authors"],100,True),n)

    grouped={key:[] for key in evidence}
    seen=set()
    for r in arr(case["reviews"],20000):
        obj(r,"evidence reviewer sha256 at decision")
        k=verify_pattern(KEY,r["evidence"]).lower()
        who=verify_pattern(KEY,r["reviewer"]).lower()
        sha=verify_pattern(HASH,r["sha256"])
        ts=stamp(r["at"])
        status=r["decision"]
        if k not in evidence or ts>at or status not in ("approve","reject") or (k,who,sha) in seen:
            raise ValueError("Unknown evidence, future review, invalid decision or duplicate receipt.")
        seen.add((k,who,sha))
        expected,ready,authors,_=evidence[k]
        if who not in authorized:
            code="unlisted_reviewer"
        elif who in authors:
            code="self_review"
        elif sha!=expected:
            code="stale_revision"
        elif ts<ready:
            code="before_ready"
        else:
            code="eligible"
        grouped[k].append({"reviewer":who,"decision":status,"status":code})
    result=[]
    for k,(_,_,_,required) in sorted(evidence.items()):
        rows=sorted(grouped[k],key=lambda r:(r["reviewer"],r["status"],r["decision"]))
        approvals=sum(r["status"]=="eligible" and r["decision"]=="approve" for r in rows)
        rejects=sum(r["status"]=="eligible" and r["decision"]=="reject" for r in rows)
        result.append({"id":k,"required":required,"approvals":approvals,"current_rejections":rejects,
                       "ready":approvals>=required and rejects==0,"review_receipts":rows})
    return {"assessment":name,"as_of":at.isoformat().replace("+00:00","Z"),"evidence":result,
            "ready":all(i["ready"] for i in result),
            "input_sha256":hashlib.sha256(raw).hexdigest(),"attribution":CREDIT}


def verify_local_files(raw, mapping_file, report):
    """Compare explicitly mapped adjacent files with the declared revisions."""
    with mapping_file.open("rb") as stream:
        mapping_raw=stream.read(CAP+1)
    if len(mapping_raw)>CAP:
        raise ValueError("File map exceeds 2 MiB.")
    mapping=json.loads(mapping_raw.decode("utf-8"),object_pairs_hook=unique)
    declared={row["id"].lower():row["sha256"] for row in json.loads(raw)["evidence"]}
    if type(mapping) is not dict or set(mapping)!=set(declared):
        raise ValueError("File map must cover the normalized evidence IDs exactly.")
    root=mapping_file.resolve().parent
    checks=[]
    for key,expected in sorted(declared.items()):
        name=verify_pattern(KEY,mapping[key])
        path=root/name
        if path.is_symlink() or not path.is_file():
            checks.append({"id":key,"status":"unavailable"})
            continue
        digest=hashlib.sha256()
        remaining=64*1024*1024
        with path.open("rb") as stream:
            while chunk:=stream.read(1024*1024):
                remaining-=len(chunk)
                if remaining<0:
                    raise ValueError("Evidence file exceeds 64 MiB.")
                digest.update(chunk)
        actual=digest.hexdigest()
        checks.append({"id":key,"status":"match" if actual==expected else "mismatch",
                       "actual_sha256":actual})
    report["file_map_sha256"]=hashlib.sha256(mapping_raw).hexdigest()
    report["local_revision_checks"]=checks
    report["ready"]=report["ready"] and all(x["status"]=="match" for x in checks)
    return report


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence_packet",type=Path)
    p.add_argument("--require-ready",action="store_true")
    p.add_argument("--file-map",type=Path,help="JSON mapping of evidence IDs to adjacent file names")
    a=p.parse_args()
    try:
        with a.evidence_packet.open("rb") as f:
            raw=f.read(CAP+1)
        report=audit(raw)
        if a.file_map is not None:
            report=verify_local_files(raw,a.file_map,report)
    except (ValueError,OSError,RecursionError) as e:
        p.exit(2,f"evidencequorum: {e}\n")
    print(json.dumps(report,sort_keys=True,indent=2))
    return int(a.require_ready and not report["ready"])


if __name__=="__main__":
    sys.exit(main())
