# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Evaluate access decisions against a normalized local authorization export."""
import argparse,json,sys
from collections import defaultdict
from pathlib import Path
CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"


def ident(s):return isinstance(s,str) and 0<len(s)<=160 and s.strip()==s


def array(doc,k,limit=10000):
    a=doc.get(k)
    if not isinstance(a,list) or len(a)>limit:raise ValueError(f"invalid {k} array")
    return a


def ids(doc,k):
    a=array(doc,k)
    if not all(ident(s) for s in a) or len(a)!=len(set(a)):raise ValueError(f"invalid or duplicate {k}")
    return set(a)


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key: "+k)
        out[k]=v
    return out


def evaluate(doc):
    if not isinstance(doc,dict) or doc.get("schema")!="sentinel.access-export.v1":raise ValueError("unexpected schema")
    users,groups=ids(doc,"users"),ids(doc,"groups")
    if not users or users & groups:raise ValueError("users and groups must be disjoint; at least one user is required")
    actors=users | groups
    parents=defaultdict(set)
    for row in array(doc,"memberships"):
        if not isinstance(row,dict) or not all(ident(row.get(k)) for k in ("member","group")):
            raise ValueError("invalid membership")
        child,parent=row["member"],row["group"]
        if child not in actors or parent not in groups:raise ValueError("unknown membership actor")
        parents[child].add(parent)
    grants=defaultdict(list); grant_ids=set()
    for row in array(doc,"grants"):
        if not isinstance(row,dict) or not all(ident(row.get(k)) for k in ("id","principal","resource","action")):
            raise ValueError("invalid grant")
        key,actor,effect=row["id"],row["principal"],row.get("effect")
        if key in grant_ids or actor not in actors or effect not in ("allow","deny"):
            raise ValueError("duplicate grant ID, unknown actor, or invalid effect")
        grants[row["resource"],row["action"]].append((actor,effect,key));grant_ids.add(key)
    requests=array(doc,"requests",1000)
    if not requests:raise ValueError("no access requests")
    results=[];cache={}; seen=set()
    for row in requests:
        if not isinstance(row,dict) or not all(ident(row.get(k)) for k in ("id","user","resource","action")):
            raise ValueError("invalid request")
        user=row["user"]
        if user not in users or row["id"] in seen:raise ValueError("unknown user or duplicate request ID")
        seen.add(row["id"])
        expected=row.get("expected")
        if expected is not None and expected not in ("allow","deny"):raise ValueError("invalid expected decision")
        if user not in cache:
            reached={user};todo=[user]
            while todo:
                for g in parents[todo.pop()]-reached:
                    reached.add(g);todo.append(g)
            cache[user]=reached
        matching=[(effect,key) for actor,effect,key in grants[row["resource"],row["action"]] if actor in cache[user]]
        denies=sorted(key for effect,key in matching if effect=="deny")
        allows=sorted(key for effect,key in matching if effect=="allow")
        decision="allow" if allows and not denies else "deny"
        results.append({"id":row["id"],"decision":decision,"expected":expected,"deny_grants":denies,"allow_grants":allows})
    return {"decisions":results,"mismatches":sum(r["expected"] is not None and r["decision"]!=r["expected"] for r in results)}


def main():
    print(CREDIT,file=sys.stderr);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("export",type=Path);a=p.parse_args()
    try:
        if not a.export.is_file() or a.export.stat().st_size>8*1024*1024:raise ValueError("expected a local JSON export up to 8 MiB")
        r=evaluate(json.loads(a.export.read_text(encoding="utf-8-sig"),object_pairs_hook=unique))
    except (OSError,ValueError,RecursionError) as e:
        print(f"evaluation failed: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True));return int(bool(r["mismatches"]))


if __name__=="__main__":
    sys.exit(main())
