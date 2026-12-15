# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse, hashlib, json, re, stat, os, sys
from datetime import datetime
from pathlib import Path

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ID=re.compile(r"[A-Z][A-Z0-9_-]{1,31}")
HEX=re.compile(r"[0-9a-f]{64}")

def require(ok):
    if not ok: raise ValueError("invalid or inconsistent review evidence")

def opaque(x):
    require(isinstance(x,str) and ID.fullmatch(x))
    return x

def point(x):
    require(isinstance(x,str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z",x))
    return datetime.fromisoformat(x[:-1]+"+00:00")

def pairs(items):
    out={}
    for k,v in items:
        require(k not in out)
        out[k]=v
    return out

def exact(data,keys):
    require(isinstance(data,dict) and set(data)==set(keys.split()))

def load(path,digest):
    require(HEX.fullmatch(digest))
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|getattr(os,"O_NOFOLLOW",0))
    with os.fdopen(fd,"rb") as f:
        require(stat.S_ISREG(os.fstat(f.fileno()).st_mode))
        raw=f.read(8_000_001)
    require(len(raw)<=8_000_000 and hashlib.sha256(raw).hexdigest()==digest)
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)

def review(p,p0,p1):
    exact(p,"campaign max_age cutoff scopes")
    campaign=opaque(p["campaign"])
    end=point(p["cutoff"])
    require(type(p["max_age"]) is int and 1<=p["max_age"]<=31*86400)
    require(isinstance(p["scopes"],list) and p["scopes"])
    authorities={}
    for item in p["scopes"]:
        exact(item,"scope owner required forbidden")
        s=opaque(item["scope"])
        require(s not in authorities)
        owner=opaque(item["owner"])
        rules=[]
        for k in ("required","forbidden"):
            require(isinstance(item[k],list))
            grants=set()
            for v in item[k]:
                require(isinstance(v,list) and len(v)==2)
                grant=tuple(map(opaque,v))
                require(grant not in grants)
                grants.add(grant)
            rules.append(grants)
        require(not rules[0]&rules[1])
        authorities[s]=(owner,*rules)
    def snapshot(doc):
        exact(doc,"campaign observed scopes")
        require(doc["campaign"]==campaign and isinstance(doc["scopes"],list))
        ts=point(doc["observed"])
        require(ts<=end)
        blocks={}
        for row in doc["scopes"]:
            exact(row,"scope complete grants")
            s=opaque(row["scope"])
            require(s in authorities and s not in blocks and type(row["complete"]) is bool and isinstance(row["grants"],list))
            grants=set()
            for g in row["grants"]:
                require(isinstance(g,list) and len(g)==2)
                key=tuple(map(opaque,g))
                require(key not in grants)
                grants.add(key)
            blocks[s]=(row["complete"],grants)
        return ts,blocks
    t0,b=snapshot(p0)
    t1,a=snapshot(p1)
    require(t0<t1)
    def diff(blocks,ts,scope,rules):
        if (end-ts).total_seconds()>p["max_age"]: return "stale",set()
        if scope not in blocks: return "missing",set()
        complete,actual=blocks[scope]
        if not complete: return "partial",set()
        _,expected,forbidden=rules
        extra=actual-expected
        rows={("missing_required",*g) for g in expected-actual}
        rows|={("forbidden" if g in forbidden else "undeclared",*g) for g in extra}
        return "complete",rows
    reports=[]
    remaining=0
    for s,rules in sorted(authorities.items()):
        prior,old=diff(b,t0,s,rules)
        current,new=diff(a,t1,s,rules)
        transitions=[]
        for issue in sorted(old|new):
            if current!="complete": disposition="unverified"
            elif issue in old and issue not in new: disposition="closed"
            elif issue in old: disposition="persisting"
            elif prior=="complete": disposition="new"
            else: disposition="present_baseline_unverified"
            transitions.append({"issue":issue[0],"subject":issue[1],"role":issue[2],"disposition":disposition})
        remaining+=bool(current!="complete" or new or prior!="complete")
        reports.append({"scope":s,"owner":rules[0],"before":prior,"after":current,"issues":transitions})
    return {"campaign":campaign,"decision":"hold" if remaining else "closed","scopes":reports}

def main():
    p=argparse.ArgumentParser(description="Offline grant-remediation recheck. "+CREDIT)
    for k in ("policy","before","after"):
        p.add_argument("--"+k,type=Path,required=True)
        p.add_argument("--"+k+"-sha256",required=True)
    a=p.parse_args()
    try:
        keys=("policy","before","after")
        evidence={k:getattr(a,k+"_sha256") for k in keys}
        result=review(*(load(getattr(a,k),evidence[k]) for k in keys))
        result["sha256"]=evidence
    except (ValueError,OSError,TypeError,KeyError,RecursionError):
        print("Invalid or inconsistent review evidence. No closure decision produced.",file=sys.stderr)
        return 2
    print(CREDIT,file=sys.stderr)
    print(json.dumps(result,sort_keys=True))
    return int(result["decision"]!="closed")

if __name__=="__main__": raise SystemExit(main())
