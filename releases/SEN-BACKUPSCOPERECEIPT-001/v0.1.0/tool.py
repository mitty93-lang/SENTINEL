# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Analyze declared control coverage from saved records."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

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

def day(value):
    value=word(value,r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    return date.fromisoformat(value)

def collection(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=20000: raise ValueError()
    return rows

def audit(data):
    import xml.etree.ElementTree as ET
    fields(data,"schema packages")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    channels=("cloud-backup","device-transfer")
    domains=set("file database sharedpref external root device_file device_database device_sharedpref device_root".split())
    def validate(domain,path):
        if not isinstance(domain,str) or domain not in domains or not isinstance(path,str) or len(path)>512:
            raise ValueError("Invalid domain or path")
        if path==".": return ()
        parts=tuple(path.removesuffix("/").split("/"))
        if any(not re.fullmatch(r"[a-zA-Z0-9._-]{1,128}",p) or p in (".","..") for p in parts):
            raise ValueError("Noncanonical path")
        return parts
    out={}
    for package in collection(data["packages"]):
        fields(package,"id extraction_xml checks")
        ident=word(package["id"]); raw=package["extraction_xml"]
        if ident in out or not isinstance(raw,str) or len(raw)>1000000 or "<!" in raw:
            raise ValueError("Invalid XML input")
        try: root=ET.fromstring(raw)
        except ET.ParseError as exc: raise ValueError("Invalid XML") from exc
        if root.tag!="data-extraction-rules" or root.attrib or (root.text or "").strip():
            raise ValueError("Unsupported extraction rules")
        rules={}; observed=set()
        for ch in root:
            if ch.tag not in (*channels,"cross-platform-transfer") or ch.tag in observed:
                raise ValueError("Unknown or duplicate channel")
            observed.add(ch.tag)
            if ch.tag=="cross-platform-transfer": continue
            if (set(ch.attrib)-({"disableIfNoEncryptionCapabilities"} if ch.tag=="cloud-backup" else set())
                    or ch.attrib.get("disableIfNoEncryptionCapabilities","true") not in ("true","false")):
                raise ValueError("Unsupported channel attribute")
            excludes=set()
            for x in ch:
                if x.tag not in ("include","exclude") or set(x.attrib)!={"domain","path"} or len(x):
                    raise ValueError("Unsupported rule")
                domain=x.attrib["domain"]; path=validate(domain,x.attrib["path"])
                if x.tag=="exclude": excludes.add((domain,path))
            rules[ch.tag]=excludes
        by_channel={c:0 for c in channels}; checks=set()
        for record in collection(package["checks"]):
            fields(record,"domain path")
            d=record["domain"]; path=validate(d,record["path"])
            if (d,path) in checks: raise ValueError("Duplicate policy check")
            checks.add((d,path))
            for c in channels:
                exclusions=rules.get(c,set())
                if not any((d,path[:i]) in exclusions for i in range(len(path)+1)):
                    by_channel[c]+=1
        out[ident]={"state":"review" if any(by_channel.values()) else "ready",
                    "paths_checked":len(checks),"not_explicitly_excluded":by_channel,
                    "cross_platform_declared_not_assessed":"cross-platform-transfer" in observed}
    return out

def main():
    parser=argparse.ArgumentParser(description="Compare Android extraction-rule exclusions with an explicit path policy.")
    parser.add_argument("packet",type=Path); args=parser.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        data,digest=read(args.packet); rows=audit(data)
    except (OSError,ValueError,RecursionError):
        print("Invalid packet",file=sys.stderr); return 2
    n=sum(x["state"]!="ready" for x in rows.values())
    print(json.dumps(dict(rows=rows,input_sha256=digest,needs_review=n),sort_keys=True))
    return int(bool(n))
if __name__=="__main__": sys.exit(main())
