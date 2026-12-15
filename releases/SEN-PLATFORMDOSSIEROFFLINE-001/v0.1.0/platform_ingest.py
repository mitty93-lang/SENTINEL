# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,csv,hashlib,io,json,re,sys
from pathlib import Path
from datetime import datetime, timedelta

SOURCES={"secureboot","deviceguard","bitlocker","audit"}
HEAD=["Machine Name","Policy Target","Subcategory","Subcategory GUID","Inclusion Setting","Exclusion Setting","Setting Value"]
def pairs(rows):
    d={}
    for k,v in rows:
        if k in d: raise ValueError("duplicate_field")
        d[k]=v
    return d
def j(data): return json.loads(data,object_pairs_hook=pairs)
def fields(x, keys):
    if not isinstance(x,dict) or set(x)!=set(keys.split()): raise ValueError("unexpected_shape")
def tag(x):
    if not isinstance(x,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",x): raise ValueError("invalid_opaque_label")
    return x
def integer(x,low,high):
    if type(x) is not int or not low<=x<=high: raise ValueError("invalid_integer")
    return x
def time(x):
    if not isinstance(x,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",x): raise ValueError("invalid_utc")
    return datetime.strptime(x,"%Y-%m-%dT%H:%M:%SZ")
def guid(x):
    if not isinstance(x,str) or not re.fullmatch(r"(?:[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}|\{[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}\})",x):
        raise ValueError("invalid_guid")
    return x.strip("{}").lower()
def read(path, limit):
    if not path.exists(): raise FileNotFoundError()
    if path.is_symlink() or not path.is_file(): raise ValueError("invalid_source_file")
    with path.open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("source_too_large")
    return raw
def assess(kind,raw,policy):
    if kind=="secureboot":
        x=raw.decode("utf-8-sig").strip()
        if x=="True": return "enabled",{"enabled":True}
        if x=="False": return "disabled",{"enabled":False}
        if x in ("Access was denied.","Cmdlet not supported on this platform."):
            return "unverified",{"reason":"access_denied" if x.startswith("Access") else "unsupported"}
        raise ValueError("unknown_secure_boot_format")
    if kind=="deviceguard":
        d=j(raw); fields(d,"VirtualizationBasedSecurityStatus SecurityServicesConfigured SecurityServicesRunning")
        def services(x):
            if x is None: return None
            if not isinstance(x,list) or len(x)>256: raise ValueError("invalid_service_array")
            v=[integer(value,0,65535) for value in x]
            if len(set(v))!=len(v) or (0 in v and len(v)!=1): raise ValueError("invalid_service_array")
            return 2 in v
        c=services(d["SecurityServicesConfigured"]); r=services(d["SecurityServicesRunning"]); v=d["VirtualizationBasedSecurityStatus"]
        if v is not None: integer(v,0,65535)
        state=("conflicting" if r is True and v in (0,1) else
               "unverified" if c is None or r is None or v not in (0,1,2) else
               "enabled" if c and r and v==2 else "disabled")
        return state,{"memory_integrity_configured":c,"memory_integrity_running":r,"vbs_status":v if v in (0,1,2) else None}
    if kind=="bitlocker":
        d=j(raw); fields(d,"VolumeStatus ProtectionStatus EncryptionPercentage")
        s,p,n=(d[k] for k in ("VolumeStatus","ProtectionStatus","EncryptionPercentage"))
        if s not in (None,"FullyEncrypted","FullyDecrypted","EncryptionInProgress","DecryptionInProgress","EncryptionPaused","DecryptionPaused") or p not in (None,"On","Off","Unknown"): raise ValueError("invalid_bitlocker_state")
        if n is not None: integer(n,0,100)
        state=("conflicting" if (s=="FullyEncrypted" and n not in (None,100) or s=="FullyDecrypted" and n not in (None,0)) else
               "unverified" if s is None or p in (None,"Unknown") or n is None else
               "enabled" if s=="FullyEncrypted" and p=="On" and n==100 else "disabled")
        return state,{"volume_state":s,"protector_on":None if p in (None,"Unknown") else p=="On","percentage":n}
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if next(reader,None)!=HEAD: raise ValueError("unrecognized_audit_header")
    actual={}; conflicts=set()
    for i,row in enumerate(reader,2):
        if i>20001 or len(row)!=7: raise ValueError("invalid_audit_row")
        if row[1]!="System": continue
        k=guid(row[3])
        if k not in policy: continue
        if row[6] not in ("0","1","2","3"): raise ValueError("unknown_audit_value")
        v=int(row[6])
        if k in actual and actual[k]!=v: conflicts.add(k)
        actual[k]=v
    observed=[{"id":policy[k][0],"state":"conflicting" if k in conflicts else "missing" if k not in actual else "matched" if actual[k]==policy[k][1] else "mismatch"} for k in sorted(policy)]
    status=("conflicting" if conflicts else "disabled" if any(r["state"]=="mismatch" for r in observed) else
            "unverified" if any(r["state"]=="missing" for r in observed) else "enabled")
    return status,{"expected_subcategories":observed}
def main():
    p=argparse.ArgumentParser(description="Ingest four saved redacted Windows posture receipts into one local checkpoint.")
    p.add_argument("manifest",type=Path); a=p.parse_args()
    try:
        d=j(read(a.manifest,262144)); fields(d,"schema host snapshot_utc max_age_hours sources audit_expected")
        if type(d["schema"]) is not int or d["schema"]!=1: raise ValueError("invalid_version")
        host=tag(d["host"]); snapshot=time(d["snapshot_utc"]); age=integer(d["max_age_hours"],1,8760)
        sources=d["sources"]
        if not isinstance(sources,list) or len(sources)>64: raise ValueError("invalid_sources")
        rules=d["audit_expected"]; policy={}; ids=set()
        if not isinstance(rules,list) or not 1<=len(rules)<=200: raise ValueError("invalid_audit_policy")
        for r in rules:
            fields(r,"id guid code")
            k=guid(r["guid"]); label=tag(r["id"])
            if k in policy or label in ids: raise ValueError("duplicate_audit_policy")
            ids.add(label); policy[k]=(label,integer(r["code"],0,3))
        buckets={k:[] for k in SOURCES}
        for s in sources:
            fields(s,"kind file observed_utc sha256")
            k=s["kind"]; name=s["file"]
            if not isinstance(k,str) or k not in SOURCES or not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,64}",name):
                raise ValueError("invalid_source_reference")
            expected=s["sha256"]
            if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected): raise ValueError("invalid_declared_sha")
            observed=time(s["observed_utc"])
            if observed>snapshot: raise ValueError("future_source")
            buckets[k].append((observed,name,expected,s["observed_utc"]))
        reports={}
        for k in sorted(SOURCES):
            rows=buckets[k]
            if not rows: reports[k]={"state":"absent","provenance":"not_authenticated"}; continue
            stamp=max(x[0] for x in rows)
            top=sorted(set(x for x in rows if x[0]==stamp))
            if len(top)>1: reports[k]={"state":"conflicting","provenance":"not_authenticated"};continue
            _,name,expected,st=top[0]
            r={"observed_utc":st,"declared_sha256":expected,"provenance":"not_authenticated"}
            reports[k]=r
            try:
                raw=read(a.manifest.parent/name,1048576)
                actual=hashlib.sha256(raw).hexdigest()
                if actual!=expected: r.update(state="malformed",reason="digest_mismatch");continue
                r["hash_verified"]=True
                state,normal=assess(k,raw,policy)
                if snapshot-stamp>timedelta(hours=age): r.update(state="stale",observed_state=state)
                else: r["state"]=state
                r["normalized"]=normal
            except FileNotFoundError: r.update(state="absent",reason="file_not_found")
            except (UnicodeError,ValueError,TypeError,OSError,csv.Error,RecursionError):
                r.update(state="malformed",reason="could_not_parse_supported_source")
        out={"schema":1,"host":host,"snapshot_utc":d["snapshot_utc"],"sources":reports,
             "ready":all(r["state"]=="enabled" for r in reports.values())}
    except (UnicodeError,ValueError,TypeError,OSError,RecursionError):
        print("invalid packet envelope",file=sys.stderr);return 2
    print(json.dumps(out,sort_keys=True))
    return int(not out["ready"])
if __name__=="__main__": sys.exit(main())
