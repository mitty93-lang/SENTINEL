# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check a saved software component dependency graph."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from collections import defaultdict, deque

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

def listing(v,cap):
    if not isinstance(v,list) or len(v)>cap:
        raise ValueError("Invalid list length")
    return v
def audit(data):
    fields(data,"schema root nodes edges approvals")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    root=word(data["root"])
    raw=listing(data["nodes"],20000)
    nodes={word(v) for v in raw}
    if root not in nodes or len(nodes)!=len(raw):
        raise ValueError("Missing root or duplicate nodes")
    graph=defaultdict(set)
    missing=set()
    indegree={n:0 for n in nodes}
    seen=set()
    for pair in listing(data["edges"],50000):
        if not isinstance(pair,list) or len(pair)!=2:
            raise ValueError("Expected parent and child aliases")
        a,b=map(word,pair)
        if a not in nodes or (a,b) in seen:
            raise ValueError("Unknown parent or duplicate edge")
        seen.add((a,b))
        if b not in nodes:
            missing.add((a,b))
        else:
            graph[a].add(b)
            indegree[b]+=1
    permissions={}
    for row in listing(data["approvals"],20000):
        fields(row,"node mode receipt")
        uid,receipt=word(row["node"]),word(row["receipt"])
        if uid==root or uid in permissions or row["mode"] not in ("direct","transitive","either"):
            raise ValueError("Duplicate or invalid approval")
        permissions[uid]=(row["mode"],receipt)
    distance={root:0}
    walk=deque([root])
    while walk:
        u=walk.popleft()
        for v in sorted(graph[u]):
            if v not in distance:
                distance[v]=distance[u]+1
                walk.append(v)
    queue=deque(n for n in sorted(nodes) if indegree[n]==0)
    while queue:
        u=queue.popleft()
        for v in graph[u]:
            indegree[v]-=1
            if indegree[v]==0:
                queue.append(v)
    findings=[{"code":"dependency_node_missing","parent":a,"node":b} for a,b in sorted(missing)]
    for n in sorted(nodes):
        if indegree[n]:
            findings.append({"code":"cycle_or_downstream_of_cycle","node":n})
        if n not in distance:
            findings.append({"code":"unreachable_component","node":n})
        elif n!=root:
            mode="direct" if distance[n]==1 else "transitive"
            p=permissions.get(n)
            if not p or p[0] not in (mode,"either"):
                findings.append({"code":"approval_missing" if not p else "approval_mode_mismatch",
                                 "node":n,"mode":mode,"minimum_depth":distance[n],
                                 "receipt":p[1] if p else None})
    return {"schema":1,"status":"review" if findings else "match","component_count":len(nodes),
            "reachable_components":len(distance),"findings":findings}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        result=audit(packet)
    except (OSError,ValueError,RecursionError) as e:
        print("DepLanes rejected input: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"]=digest
    print(json.dumps(result,indent=2,sort_keys=True))
    return int(result["status"]=="review")
if __name__=="__main__":
    sys.exit(main())
