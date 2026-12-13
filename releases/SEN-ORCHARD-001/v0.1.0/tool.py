# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC
"""OrchardScope: inventory approved local iOS package metadata without installation."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import stat
import sys
from zipfile import BadZipFile, ZipFile

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC — https://github.com/mitty93-lang/SENTINEL"
LIMIT=512*1024
ARCHIVE_CAP=1024**3
PART=r"[A-Za-z0-9._][A-Za-z0-9 ._()-]{0,119}"
APP=re.compile(r"Payload/("+PART+r")\.app/Info\.plist")
EXT=re.compile(r"Payload/("+PART+r")\.app/PlugIns/("+PART+r")\.appex/Info\.plist")
ID=re.compile(r"[A-Za-z0-9]+(?:[.-][A-Za-z0-9]+)*",re.ASCII)
VERSION=re.compile(r"[0-9]{1,8}(?:\.[0-9]{1,8}){0,3}(?:[A-Za-z]{1,3}[0-9]{1,5})?",re.ASCII)
NUMERIC=re.compile(r"[0-9]{1,8}(?:\.[0-9]{1,8}){0,3}",re.ASCII)
PURPOSE=re.compile(r"NS[A-Za-z0-9]{1,100}UsageDescription",re.ASCII)
APPLE_DTD=re.compile(rb'<!DOCTYPE\s+plist\s+PUBLIC\s+"-//Apple//DTD PLIST 1\.0//EN"\s+"http://www\.apple\.com/DTDs/PropertyList-1\.0\.dtd"\s*>')
DECLARATION=re.compile(rb'<!\s*(?:DOCTYPE|ENTITY)\b',re.I)


class StrictDict(dict):
    def __setitem__(self,key,value):
        if key in self:raise ValueError("duplicate plist key")
        super().__setitem__(key,value)


def plist(b):
    if len(b)>LIMIT:raise ValueError("Info.plist exceeds 512 KiB")
    if not b.startswith(b"bplist00"):
        if b"\x00" in b or DECLARATION.search(APPLE_DTD.sub(b"",b)):
            raise ValueError("unsupported XML declaration in Info.plist")
        b.decode("utf-8-sig")
    try:d=plistlib.loads(b,dict_type=StrictDict)
    except (plistlib.InvalidFileException,ValueError,OverflowError,TypeError,RecursionError) as e:
        raise ValueError("invalid Info.plist") from e
    if type(d) is not StrictDict:raise ValueError("expected a property list dictionary")
    return d


def text(d,k,pattern,required=False):
    value=d.get(k)
    if value is None and not required:return None
    if type(value) is not str or len(value)>224 or not pattern.fullmatch(value):
        raise ValueError(f"invalid value for {k}")
    return value


def metadata(raw,kind,member):
    d=plist(raw)
    ident=text(d,"CFBundleIdentifier",ID,required=True)
    release=text(d,"CFBundleShortVersionString",NUMERIC)
    build=text(d,"CFBundleVersion",VERSION)
    minimum=text(d,"MinimumOSVersion",NUMERIC)
    platforms=d.get("CFBundleSupportedPlatforms",[])
    if type(platforms) is not list or len(platforms)>16 or any(type(x) is not str or len(x)>48 or not ID.fullmatch(x) for x in platforms):
        raise ValueError("invalid supported platforms")
    keys=sorted(k for k,v in d.items() if type(k) is str and PURPOSE.fullmatch(k) and type(v) is str and v.strip())
    return {"kind":kind,"member":member,"bundle_id":ident,"release_version":release,"build_version":build,
            "minimum_os":minimum,"platforms":sorted(set(platforms)),"usage_description_keys":keys,
            "info_sha256":hashlib.sha256(raw).hexdigest()}


def open_regular(path):
    if not stat.S_ISREG(path.lstat().st_mode):raise ValueError("input must be a regular non-symlink file")
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
    f=os.fdopen(fd,"rb")
    if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):f.close();raise ValueError("expected regular input")
    return f


def member(z,name):
    info=z.getinfo(name)
    mode=(info.external_attr>>16)&0o170000
    if mode not in (0,stat.S_IFREG) or info.file_size>LIMIT or info.flag_bits&1:
        raise ValueError("invalid or encrypted bundle metadata member")
    with z.open(info) as f:return f.read(LIMIT+1)


def inspect(p):
    suffix=p.suffix.lower()
    if suffix not in (".ipa",".plist"):raise ValueError("supported inputs are .ipa and .plist")
    with open_regular(p) as f:
        before=os.fstat(f.fileno())
        if not 1<=before.st_size<=(ARCHIVE_CAP if suffix==".ipa" else LIMIT):
            raise ValueError("input size is outside supported bounds")
        if suffix==".ipa":
            with ZipFile(f) as z:
                names=z.namelist()
                if len(names)>30_000 or len(set(names))!=len(names):raise ValueError("duplicate or excessive IPA member names")
                roots=[name for name in names if APP.fullmatch(name)]
                if len(roots)!=1:raise ValueError("expected one top-level app Info.plist under Payload")
                app=APP.fullmatch(roots[0])[1]
                ext=[n for n in names if EXT.fullmatch(n) and EXT.fullmatch(n)[1]==app]
                if len(ext)>128:raise ValueError("extension count exceeds 128")
                rows=[metadata(member(z,roots[0]),"app",roots[0])]
                rows.extend(metadata(member(z,n),"extension",n) for n in sorted(ext))
        else:rows=[metadata(f.read(LIMIT+1),"standalone",None)]
        if len({r["bundle_id"] for r in rows})!=len(rows):raise ValueError("duplicate bundle IDs within package")
        f.seek(0);h=hashlib.sha256();n=0
        while True:
            b=f.read(1024*1024)
            if not b:break
            n+=len(b)
            if n>before.st_size:raise ValueError("input size changed during read")
            h.update(b)
        after=os.fstat(f.fileno())
        if (n,after.st_size,after.st_mtime_ns,after.st_ctime_ns)!=(before.st_size,before.st_size,before.st_mtime_ns,before.st_ctime_ns):
            raise ValueError("input changed during inspection")
    return {"input_name":p.name,"input_sha256":h.hexdigest(),"input_bytes":n,"bundles":rows}


def clean(value):
    if isinstance(value,str) and (value.lstrip().startswith(("=","+","-","@")) or value[:1] in ("\t","\n","\r")):
        return "'"+value
    return value


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("inputs",nargs="+",type=Path)
    p.add_argument("--format",choices=("json","csv"),default="json")
    a=p.parse_args()
    try:
        if not 1<=len(a.inputs)<=32:raise ValueError("expected 1 to 32 selected files")
        results=[inspect(x) for x in a.inputs]
    except (OSError,BadZipFile,ValueError,RecursionError,RuntimeError,OverflowError) as ex:p.exit(2,f"{ex}\n")
    if a.format=="json":
        print(json.dumps({"schema_version":1,"catalogue_id":"SEN-CY-13-03","inputs":results},indent=2,sort_keys=True))
    else:
        w=csv.writer(sys.stdout,lineterminator="\n")
        w.writerow(("input_name","kind","bundle_id","release","build","minimum_os","platforms","usage_keys","info_sha256","input_sha256"))
        for entry in results:
            for r in entry["bundles"]:
                w.writerow(map(clean,(entry["input_name"],r["kind"],r["bundle_id"],r["release_version"],r["build_version"],
                                      r["minimum_os"],";".join(r["platforms"]),";".join(r["usage_description_keys"]),
                                      r["info_sha256"],entry["input_sha256"])))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
