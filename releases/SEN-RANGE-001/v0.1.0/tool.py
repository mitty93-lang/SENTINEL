# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Check offline range configuration and fixture digests before an exercise."""
import argparse,hashlib,ipaddress,json,re,sys
from pathlib import Path
CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
LAB_NETS=tuple(map(ipaddress.ip_network,("10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","fc00::/7")))


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key: "+k)
        d[k]=v
    return d


def verify_fixture(root, name, expect):
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*",name) or any(p in (".","..") for p in name.split("/")):
        raise ValueError("fixture paths must be relative and confined to the manifest directory")
    if not isinstance(expect,str) or not re.fullmatch(r"[a-f0-9]{64}",expect):
        raise ValueError("expected lowercase SHA-256")
    p=root
    for part in name.split("/"):
        p=p/part
        if p.is_symlink(): return "symlink_not_allowed"
    if not p.resolve().is_relative_to(root):return "fixture_outside_root"
    if not p.is_file():return "fixture_missing"
    h=hashlib.sha256()
    with p.open("rb") as stream:
        while b:=stream.read(1024*1024):h.update(b)
    return "match" if h.hexdigest()==expect else "digest_mismatch"


def check(doc,root):
    if not isinstance(doc,dict) or doc.get("schema")!="sentinel.range-manifest.v1":
        raise ValueError("expected sentinel.range-manifest.v1")
    nets,nodes,fixtures=(doc.get(k) for k in ("networks","nodes","fixtures"))
    if not all(isinstance(a,list) and a and len(a)<=1000 for a in (nets,nodes,fixtures)):
        raise ValueError("networks, nodes and fixtures must each contain 1 to 1000 rows")
    if type(doc.get("external_egress")) is not bool:
        raise ValueError("external_egress must be a boolean")
    ranges=[]; findings=[]
    if doc["external_egress"]:findings.append({"type":"external_egress_declared"})
    for s in nets:
        if not isinstance(s,str) or "/" not in s:raise ValueError("networks must be CIDR strings")
        n=ipaddress.ip_network(s,strict=True)
        if not any(n.version==b.version and n.subnet_of(b) for b in LAB_NETS):
            findings.append({"type":"network_outside_private_range","network":str(n)})
        if any(n.version==other.version and n.overlaps(other) for other in ranges):
            findings.append({"type":"overlapping_network","network":str(n)})
        ranges.append(n)
    ids=set(); ips=set()
    for row in nodes:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"].strip() or row["id"] in ids:
            raise ValueError("invalid or duplicate node ID")
        key=row["id"];ids.add(key)
        if not isinstance(row.get("ip"),str) or "%" in row["ip"]:raise ValueError("node IP must be an unscoped literal")
        ip=ipaddress.ip_address(row["ip"])
        if ip in ips: findings.append({"type":"duplicate_node_ip","node":key})
        ips.add(ip)
        matches=[n for n in ranges if ip.version==n.version and ip in n]
        if not matches:
            findings.append({"type":"node_outside_declared_network","node":key})
        elif ip.version==4 and all(n.prefixlen<31 and ip in (n.network_address,n.broadcast_address) for n in matches):
            findings.append({"type":"reserved_node_ip","node":key})
    results=[]; seen=set()
    for row in fixtures:
        if not isinstance(row,dict) or not isinstance(row.get("path"),str) or row["path"].casefold() in seen:
            raise ValueError("invalid or duplicate fixture path")
        name=row["path"];seen.add(name.casefold())
        state=verify_fixture(root,name,row.get("sha256"))
        results.append({"path":name,"status":state})
        if state!="match":findings.append({"type":state,"path":name})
    return {"node_count":len(nodes),"network_count":len(nets),"fixtures":results,"findings":findings,
            "scope":"manifest declarations and local fixture bytes"}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    a=p.parse_args()
    try:
        if not a.manifest.is_file() or a.manifest.stat().st_size>2*1024*1024:
            raise ValueError("expected a manifest file up to 2 MiB")
        data=json.loads(a.manifest.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)
        result=check(data,a.manifest.resolve().parent)
    except (OSError,ValueError,RecursionError) as e:
        print(f"preflight failed: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return int(bool(result["findings"]))


if __name__=="__main__":
    sys.exit(main())
