# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Merge local SARIF 2.1.0 reports into a source-traceable JSON findings index."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote,urlsplit

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
CAP=8*1024*1024
MAX_FINDINGS=100_000
LEVELS={"none","note","warning","error"}


def pairs(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def invalid(_):
    raise ValueError("invalid JSON constant")


def obj(x,label):
    if not isinstance(x,dict): raise ValueError("invalid "+label)
    return x


def arr(x,label):
    if not isinstance(x,list): raise ValueError("invalid "+label)
    return x


def label(x):
    if not isinstance(x,str) or not x.strip() or len(x)>256 or any(ord(c)<32 or ord(c)==127 for c in x):
        raise ValueError("invalid SARIF identifier")
    return x


def index(j,seq):
    if type(j) is not int or not 0<=j<len(seq): raise ValueError("invalid SARIF index")
    return seq[j]


def read(path,limit=CAP):
    if not path.is_file(): raise ValueError("report must be a regular file")
    with path.open("rb") as f: raw=f.read(limit+1)
    if len(raw)>limit: raise ValueError("report exceeds size limit")
    return raw


def uri_key(uri):
    if not isinstance(uri,str) or not uri or len(uri)>1024 or re.search(r"%(?![a-fA-F0-9]{2})",uri):
        return None
    if any(ord(c)<32 or ord(c)==127 for c in uri):
        return None
    p=urlsplit(uri)
    q=unquote(p.path,errors="strict")
    if (p.scheme or p.netloc or p.query or p.fragment or q.startswith("/") or "\\" in q
            or any(c in q for c in ("?",":","#","%")) or any(ord(c)<32 or ord(c)==127 for c in q)):
        return None
    parts=[s for s in q.split("/") if s!="."]
    return "/".join(parts) if parts and all(s and s!=".." for s in parts) else None


def point(x):
    if type(x) is not int or not 1<=x<=2_147_483_647: raise ValueError("invalid SARIF region")
    return x


def location(raw,artifacts):
    loc=obj(raw,"location")
    if "physicalLocation" not in loc: return None
    phys=obj(loc["physicalLocation"],"physical location")
    a=obj(phys.get("artifactLocation",{}),"artifact location")
    uri=a.get("uri")
    base=a.get("uriBaseId")
    if "index" in a:
        ref=obj(index(a["index"],artifacts),"artifact")
        src=obj(ref.get("location",{}),"indexed location")
        if uri is not None and src.get("uri") not in (None,uri): return None
        uri=uri if uri is not None else src.get("uri")
        base=base if base is not None else src.get("uriBaseId")
    path=uri_key(uri) if base is None else None
    if not path: return None
    r=obj(phys.get("region",{}),"region")
    if "startLine" not in r: return None
    line=point(r["startLine"]);end=point(r.get("endLine",line))
    col=point(r["startColumn"]) if "startColumn" in r else 0
    end_col=point(r["endColumn"]) if "endColumn" in r else 0
    if end<line or (end==line and col and end_col and end_col<col):
        raise ValueError("inverted SARIF region")
    return path,line,col,end,end_col


def normalize(raw):
    d=obj(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=pairs,parse_constant=invalid),"document")
    if d.get("version")!="2.1.0": raise ValueError("only SARIF 2.1.0 is supported")
    for ri,run in enumerate(arr(d.get("runs"),"runs")):
        run=obj(run,"run")
        driver=obj(obj(run.get("tool"),"tool").get("driver"),"driver")
        name=label(driver.get("name"))
        rules=arr(driver.get("rules",[]),"rules")
        by_id={}
        for item in rules:
            q=obj(item,"rule"); k=label(q.get("id"))
            if k in by_id: raise ValueError("duplicate SARIF rule ID")
            by_id[k]=q
        artifacts=arr(run.get("artifacts",[]),"artifacts")
        for fi,r in enumerate(arr(run.get("results",[]),"results")):
            r=obj(r,"result")
            rid=r.get("ruleId")
            rule={}
            if r.get("ruleIndex",-1)!=-1:
                rule=obj(index(r["ruleIndex"],rules),"rule")
                if rid is not None and rid!=rule.get("id"): raise ValueError("conflicting rule ID and index")
                rid=rule.get("id")
            elif rid is not None:
                rule=by_id.get(label(rid),{})
            rid=label(rid) if rid is not None else None
            level=r.get("level",obj(rule.get("defaultConfiguration",{}),"rule configuration").get("level","warning"))
            if not isinstance(level,str) or level not in LEVELS: raise ValueError("invalid SARIF result level")
            locs=arr(r.get("locations",[]),"locations")
            points=[location(x,artifacts) for x in locs]
            mergeable=bool(rid and points and all(p is not None for p in points))
            yield ri,fi,name,rid,level,tuple(sorted(set(p for p in points if p))),mergeable


def combine(blobs):
    seen=set(); groups={}; result_count=0
    for raw in blobs:
        sha=hashlib.sha256(raw).hexdigest()
        if sha in seen: continue
        seen.add(sha)
        for ri,fi,tool,rule,level,points,mergeable in normalize(raw):
            result_count+=1
            if result_count>MAX_FINDINGS: raise ValueError("too many imported results")
            key=(tool,rule,points) if mergeable else (sha,ri,fi)
            if key not in groups:
                groups[key]={"tool":tool,"rule":rule,"mergeable":mergeable,
                    "locations":[{"path":q[0],"start_line":q[1],"start_column":q[2] or None,
                                  "end_line":q[3],"end_column":q[4] or None} for q in points],
                    "observations":[]}
            groups[key]["observations"].append({"source_sha256":sha,"run":ri,"result":fi,"level":level})
    rows=[]
    for entry in groups.values():
        entry["observations"].sort(key=lambda o:(o["source_sha256"],o["run"],o["result"]))
        entry["severity_conflict"]=len({o["level"] for o in entry["observations"]})>1
        rows.append(entry)
    rows.sort(key=lambda e:json.dumps(e,sort_keys=True))
    return {"schema":"sentinel.sarif-findings-index.v1","source_sha256":sorted(seen),
            "imported_results":result_count,"finding_groups":len(rows),"findings":rows}


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports",nargs="+",type=Path)
    ns=parser.parse_args()
    try:
        if not 2<=len(ns.reports)<=8: raise ValueError("supply 2–8 local reports")
        found=combine(read(path) for path in ns.reports)
    except (ValueError,OSError,RecursionError) as exc:
        print("SARIF merger:",exc,file=sys.stderr)
        return 2
    print(json.dumps(found,indent=2,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
