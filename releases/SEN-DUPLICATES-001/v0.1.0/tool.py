# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""ReportKin groups user-supplied duplicate keys for local disclosure triage."""
import argparse,csv,hashlib,io,json,re,sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]{0,63}\Z",re.ASCII)
UTC=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z",re.ASCII)
FIELD=("report_id","asset_id","finding_type","root_cause_key","received_at","state")
MAX=4*1024*1024

def read(p):
    with p.open("rb") as f: b=f.read(MAX+1)
    if len(b)>MAX:raise ValueError("Input exceeds 4 MiB")
    return b

def rowdata(data):
    r=csv.reader(io.StringIO(data.decode("utf-8-sig"),newline=""),strict=True)
    if tuple(next(r,()))!=FIELD:raise ValueError("Expected the documented CSV header and column order")
    out={}
    for seq,vals in enumerate(r,2):
        if len(vals)!=len(FIELD) or seq>20001:
            raise ValueError(f"Invalid record size or field count at row {seq}")
        id_,asset,kind,key,time,state=vals
        if any(not KEY.fullmatch(s) for s in (id_,asset,kind,key)) or id_ in out:
            raise ValueError(f"Invalid or repeated identifier at row {seq}")
        if not UTC.fullmatch(time) or state not in ("open","resolved","withdrawn"):
            raise ValueError(f"Expected UTC reception time and valid state at row {seq}")
        try:datetime.fromisoformat(time[:-1]+"+00:00")
        except ValueError as e:raise ValueError(f"Invalid date at row {seq}") from e
        out[id_]={"key":(asset,kind,key),"time":time,"state":state}
    return out

def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("Duplicate JSON key")
        out[k]=v
    return out

def audit(source,decisions=None):
    rows=rowdata(source)
    links={};distinct=set()
    groups=defaultdict(list)
    for id_,v in rows.items():
        if v["state"]!="withdrawn":
            groups[v["key"]].append(id_)
    for ids in groups.values():
        ids.sort(key=lambda k:(rows[k]["time"],k))
    lead={id_:ids[0] for ids in groups.values() for id_ in ids}
    if decisions is not None:
        ds=json.loads(decisions,object_pairs_hook=unique)
        if not isinstance(ds,list) or len(ds)>len(rows):
            raise ValueError("Expected one reviewer decision per applicable report at most")
        repeated=set()
        for d in ds:
            if not isinstance(d,dict) or set(d)!={"report_id","decision","canonical"}:
                raise ValueError("Invalid reviewer decision")
            id_,action,target=d["report_id"],d["decision"],d["canonical"]
            if not isinstance(id_,str) or id_ not in lead or id_ in repeated or lead[id_]==id_:
                raise ValueError("Reviewer decisions apply once to non-canonical active report IDs")
            repeated.add(id_)
            if target!=lead[id_]:
                raise ValueError("Decision target must match this report's exact-group canonical record")
            if action=="confirm_duplicate":links[id_]=target
            elif action=="keep_separate":distinct.add(id_)
            else:raise ValueError("Unknown reviewer decision")
    out=[]
    for k,ids in sorted(groups.items()):
        if len(ids)<2:continue
        digest=hashlib.sha256(json.dumps(k,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
        out.append({"group":digest,"canonical":ids[0],"members":[
            {"report_id":i,"state":"confirmed_duplicate" if i in links else "kept_separate" if i in distinct else "suggested"}
            for i in ids[1:]]})
    return {"schema":"sentinel.reportkin.v1","attribution":ATTR,"source_sha256":hashlib.sha256(source).hexdigest(),
      "decision_sha256":hashlib.sha256(decisions).hexdigest() if decisions is not None else None,
      "reports_seen":len(rows),"withdrawn":sum(x["state"]=="withdrawn" for x in rows.values()),
      "reviewed_duplicates":len(links),"reviewed_distinct":len(distinct),"clusters":out}

def main(argv=None):
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("reports",type=Path)
    p.add_argument("--decisions",type=Path)
    a=p.parse_args(argv)
    try:
        result=audit(read(a.reports),read(a.decisions) if a.decisions else None)
        print(json.dumps(result,indent=2,sort_keys=True))
    except (OSError,ValueError,csv.Error,RecursionError) as e:p.exit(2,f"reportkin: {e}\n")
    return 0
if __name__=="__main__":
    sys.exit(main())
