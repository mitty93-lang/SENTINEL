# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,contextlib,csv,hashlib,io,json,runpy,sys
from pathlib import Path
from collections import Counter

base=runpy.run_path(str(Path(__file__).with_name("platform_ingest.py")),run_name="checkpoint")
read,parse,fields,tag=(base[x] for x in ("read","j","fields","tag"))
kinds=base["SOURCES"]; assess0=base["assess"]
actions={"absent":"obtain an authorized receipt","malformed":"repair projection or verify the expected digest",
         "stale":"obtain a current authorized receipt","conflicting":"reconcile independent observations",
         "disabled":"review failed policy checks with the control owner","unverified":"confirm the control using supported saved evidence"}
def review(manifest,policy):
    policy_raw=read(policy,65536); p=parse(policy_raw)
    fields(p,"schema host owners applicability required_volumes")
    if type(p["schema"]) is not int or p["schema"]!=1: raise ValueError("invalid routing policy")
    host=tag(p["host"]); owners=p["owners"]; applies=p["applicability"]
    if not isinstance(owners,dict) or set(owners)!=kinds or not isinstance(applies,dict) or set(applies)!=kinds: raise ValueError("incomplete routing policy")
    for k in kinds:
        tag(owners[k])
        if applies[k] not in ("required","excluded_by_policy"): raise ValueError("invalid applicability")
    if not any(v=="required" for v in applies.values()): raise ValueError("all sources excluded")
    volumes=p["required_volumes"]
    if not isinstance(volumes,list) or len(volumes)>128: raise ValueError("invalid volume roster")
    volume_ids=set(map(tag,volumes))
    if len(volume_ids)!=len(volumes) or (applies["bitlocker"]=="required" and not volume_ids): raise ValueError("invalid volume scope")
    if tag(parse(read(manifest,262144))["host"])!=host: raise ValueError("manifest and routing host differ")
    def assess(kind,raw,audit_policy):
        if kind=="audit":
            records=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
            next(records,None); names=set()
            for i,row in enumerate(records,1):
                if i>20000: raise ValueError("audit bound")
                if len(row)!=7: raise ValueError("malformed audit row")
                if row[1]=="System": names.add(row[0].strip().casefold())
            if len(names)>1: return "conflicting",{"reason":"multiple_machine_labels_in_one_export"}
        if kind!="bitlocker": return assess0(kind,raw,audit_policy)
        d=parse(raw);fields(d,"volumes");rows=d["volumes"]
        if not isinstance(rows,list) or len(rows)>256: raise ValueError("invalid BitLocker inventory")
        evaluated={}
        for row in rows:
            fields(row,"id VolumeStatus ProtectionStatus EncryptionPercentage")
            label=tag(row["id"])
            projection={k:v for k,v in row.items() if k!="id"}
            state,norm=assess0(kind,json.dumps(projection).encode(),audit_policy)
            if label in evaluated: return "conflicting",{"reason":"duplicate_volume_evidence"}
            evaluated[label]=(state,norm)
        states={k:evaluated.get(k,("absent",{}))[0] for k in sorted(volume_ids)}
        order=("conflicting","disabled","absent","unverified")
        result=next((s for s in order if s in states.values()),"enabled")
        return result,{"required_volume_states":states,"unscoped_volumes":len(evaluated.keys()-volume_ids)}
    main=base["main"]; main.__globals__["assess"]=assess
    saved=sys.argv; stdout=io.StringIO()
    try:
        sys.argv=["platform_ingest.py",str(manifest)]
        with contextlib.redirect_stdout(stdout): code=main()
    finally: sys.argv=saved
    if code==2: raise ValueError("invalid ingestion envelope")
    out=json.loads(stdout.getvalue())
    tasks=[]; reported={}
    for k,r in sorted(out["sources"].items()):
        routed=owners[k]
        if applies[k]!="required":
            reported[k]={"state":"excluded_by_policy","owner":routed}; continue
        state=r["state"]
        reported[k]={"state":state,"owner":routed,**{x:r[x] for x in ("declared_sha256","hash_verified","provenance","observed_utc","observed_state","reason","normalized") if x in r}}
        if state!="enabled": tasks.append({"control":k,"owner":routed,"state":state,"next_review_step":actions[state]})
    return {"schema":1,"host":host,"snapshot_utc":out["snapshot_utc"],"routing_policy_sha256":hashlib.sha256(policy_raw).hexdigest(),
            "source_states":dict(Counter(r["state"] for r in reported.values())),"ready":not tasks,"controls":reported,"review_queue":tasks}
def main():
    p=argparse.ArgumentParser(description="Generate an owner-routed assessment from a saved platform checkpoint.")
    p.add_argument("manifest",type=Path);p.add_argument("routing_policy",type=Path);a=p.parse_args()
    try: out=review(a.manifest,a.routing_policy)
    except (OSError,ValueError,TypeError,KeyError,RecursionError): p.exit(2,"invalid review packet or routing policy\n")
    print(json.dumps(out,sort_keys=True))
    return int(not out["ready"])
if __name__=="__main__":sys.exit(main())
