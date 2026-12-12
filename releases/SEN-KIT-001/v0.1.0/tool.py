# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Capture and restore a passive training kit with content-addressed files."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
SCHEMA="sentinel.classroom-kit-lock.v1"
PART=re.compile(r"[a-z0-9][a-z0-9._-]{0,63}")
HEX=re.compile(r"[a-f0-9]{64}")
RESERVED={"con","prn","aux","nul","clock$",*(f"com{x}" for x in range(10)),*(f"lpt{x}" for x in range(10))}
ROLES={"handout","facilitator","reference","worksheet"}
EXT={".md",".txt",".csv"}
TOTAL=16*1024*1024
LOCK_SIZE=256*1024


def unique(items):
    r={}
    for k,v in items:
        if k in r: raise ValueError("duplicate JSON key")
        r[k]=v
    return r


def decoded(raw):
    return json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)


def encoded(obj):
    return (json.dumps(obj,sort_keys=True,indent=2)+"\n").encode()


def digest(buf):
    return hashlib.sha256(buf).hexdigest()


def field(x,keys):
    if not isinstance(x,dict) or x.keys()!=set(keys.split()):raise ValueError("invalid kit record fields")
    return x


def atom(x):
    if (not isinstance(x,str) or not PART.fullmatch(x) or x.endswith(".")
            or x.split(".")[0] in RESERVED):
        raise ValueError("name must be a portable lowercase identifier")
    return x


def relative(x):
    if not isinstance(x,str) or len(x)>320:raise ValueError("invalid material path")
    parts=tuple(atom(s) for s in x.split("/"))
    if Path(parts[-1]).suffix not in EXT:raise ValueError("only .md, .txt and .csv materials are accepted")
    return parts


def no_link(path):
    return not path.is_symlink() and not (hasattr(path,"is_junction") and path.is_junction())


def safe_root(path):
    if not path.is_dir() or not no_link(path):raise ValueError("root must be a directory, not a link")
    return path.resolve(strict=True)


def source(root,parts):
    root=safe_root(root);p=root
    for part in parts:
        p=p/part
        if not no_link(p):raise ValueError("linked source is not accepted")
    if not p.resolve(strict=True).is_relative_to(root):raise ValueError("material escapes source root")
    return p


def read(path,cap):
    before=path.lstat()
    if not stat.S_ISREG(before.st_mode):raise ValueError("material is not a regular file")
    with os.fdopen(os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0)),"rb") as f:
        a=os.fstat(f.fileno())
        if not stat.S_ISREG(a.st_mode) or (a.st_dev,a.st_ino)!=(before.st_dev,before.st_ino):
            raise ValueError("source changed before read")
        b=f.read(cap+1);z=os.fstat(f.fileno())
    if (a.st_size,a.st_mtime_ns,a.st_ctime_ns)!=(z.st_size,z.st_mtime_ns,z.st_ctime_ns):
        raise ValueError("source changed during read")
    if len(b)>cap:raise ValueError("material byte budget exceeded")
    return b


def text_material(raw):
    s=raw.decode("utf-8-sig")
    if any((ord(c)<32 and c not in "\n\r\t") or ord(c)==127 for c in s):
        raise ValueError("material must be passive UTF-8 text")
    return raw


def items(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=128:raise ValueError("expected 1–128 materials")
    return rows


def role(x):
    if not isinstance(x,str) or x not in ROLES:raise ValueError("invalid classroom role")
    return x


def assert_paths(paths):
    if len(set(paths))!=len(paths):raise ValueError("duplicate output path")
    all_paths=set(paths)
    if any(path[:i] in all_paths for path in paths for i in range(1,len(path))):
        raise ValueError("file and directory paths conflict")


def write_fresh(out,files):
    out.mkdir()
    for parts,raw in files:
        p=out.joinpath(*parts)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open("xb") as f:f.write(raw)


def capture(root,plan,out):
    d=field(decoded(read(plan,LOCK_SIZE)),"kit version materials")
    kit,version=atom(d["kit"]),atom(d["version"])
    rows=[]
    for value in items(d["materials"]):
        r=field(value,"path role"); path=relative(r["path"]); rows.append((path,role(r["role"])))
    assert_paths([q for q,_ in rows])
    blobs={};records=[];total=0
    for path,kind in sorted(rows):
        b=text_material(read(source(root,path),TOTAL-total));total+=len(b);h=digest(b)
        blobs[h]=b
        records.append(dict(path="/".join(path),role=kind,sha256=h,size=len(b)))
    lock=encoded(dict(schema=SCHEMA,attribution=CREDIT,kit=kit,version=version,materials=records))
    write_fresh(out,[(("kit-lock.json",),lock),*((("objects",k),b) for k,b in sorted(blobs.items()))])
    return dict(kit=kit,version=version,lock_sha256=digest(lock),material_count=len(records),object_count=len(blobs))


def restore(snapshot,out,expected):
    raw=read(source(snapshot,("kit-lock.json",)),LOCK_SIZE)
    if not isinstance(expected,str) or not HEX.fullmatch(expected) or digest(raw)!=expected:
        raise ValueError("pinned lock digest does not match")
    d=field(decoded(raw),"schema attribution kit version materials")
    if d["schema"]!=SCHEMA or d["attribution"]!=CREDIT:raise ValueError("unsupported kit lock")
    kit,version=atom(d["kit"]),atom(d["version"]);total=0;outfiles=[];blobs={}
    for value in items(d["materials"]):
        r=field(value,"path role sha256 size");path=relative(r["path"]);role(r["role"])
        h,size=r["sha256"],r["size"]
        if not isinstance(h,str) or not HEX.fullmatch(h) or type(size) is not int or not 0<=size<=TOTAL:
            raise ValueError("invalid content reference")
        total+=size
        if total>TOTAL:raise ValueError("material byte budget exceeded")
        if h not in blobs:
            blobs[h]=text_material(read(source(snapshot,("objects",h)),size))
        b=blobs[h]
        if len(b)!=size or digest(b)!=h:raise ValueError("material digest or length mismatch")
        outfiles.append((path,b))
    assert_paths([q for q,_ in outfiles])
    write_fresh(out,sorted(outfiles))
    return dict(kit=kit,version=version,lock_sha256=expected,material_count=len(outfiles),object_count=len(blobs))


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    c=sub.add_parser("capture");c.add_argument("root",type=Path);c.add_argument("plan",type=Path);c.add_argument("snapshot",type=Path)
    r=sub.add_parser("restore");r.add_argument("snapshot",type=Path);r.add_argument("output",type=Path);r.add_argument("--lock-sha256",required=True)
    a=parser.parse_args()
    try:
        result=capture(a.root,a.plan,a.snapshot) if a.action=="capture" else restore(a.snapshot,a.output,a.lock_sha256)
    except (OSError,ValueError,RecursionError) as e:
        print("classroom kit:",e,file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0


if __name__=="__main__":
    sys.exit(main())
