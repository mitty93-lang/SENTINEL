# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Combine offline Cobertura reports into a deduplicated line coverage union."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

CREDIT="SENTINEL | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC"
LIMIT=2*1024*1024
FILENAME=re.compile(r"[A-Za-z0-9_. /-]{1,256}",re.ASCII)
NUM=re.compile(r"[0-9]{1,10}",re.ASCII)
STANDARD_DOCTYPE=re.compile(r'^([\s\S]*?)<!DOCTYPE\s+coverage\s+SYSTEM\s+(["\x27])https?://cobertura\.sourceforge\.net/xml/coverage-04\.dtd\2\s*>')


def filename(value):
    p=value.replace(chr(92),"/") if isinstance(value,str) else ""
    if not FILENAME.fullmatch(p) or any(x in {"",".",".."} or x!=x.strip() for x in p.split("/")):
        raise ValueError("filename must be a consistent safe relative label")
    return p


def number(value,low,high):
    if not isinstance(value,str) or not NUM.fullmatch(value) or not low<=int(value)<=high:
        raise ValueError("invalid line number or hit count")
    return int(value)


def xml_root(raw):
    contents=raw.decode("utf-8-sig")
    # Strip only the familiar external declaration, without resolving it.
    if "<!DOCTYPE" in contents:
        m=STANDARD_DOCTYPE.match(contents)
        if m and re.fullmatch(r'\s*(?:<\?xml[^<>]*\?>\s*)?',m[1]):
            contents=contents[:len(m[1])]+contents[m.end():]
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)",contents,re.I):
        raise ValueError("unsupported XML declarations")
    root=ET.fromstring(contents)
    if root.tag!="coverage":raise ValueError("expected Cobertura coverage document")
    return root


def merge(inputs):
    by_file={}
    seen=set()
    observations=0
    for raw in inputs:
        if len(raw)>LIMIT:raise ValueError("report exceeds 2 MiB")
        digest=hashlib.sha256(raw).hexdigest()
        if digest in seen:continue
        seen.add(digest)
        root=xml_root(raw)
        for node in root.findall("./packages/package/classes/class"):
            path=filename(node.get("filename"))
            for line in node.findall("./lines/line"):
                observations+=1
                if observations>250000:raise ValueError("reports exceed 250,000 line declarations")
                n=number(line.get("number"),1,10**9)
                hit=number(line.get("hits"),0,10**9)>0
                lines=by_file.setdefault(path,{})
                lines[n]=lines.get(n,False) or hit
    files=[]
    for p,items in sorted(by_file.items()):
        files.append(dict(filename=p,covered=sum(items.values()),instrumented=len(items),
                          lines=[dict(number=n,covered=found) for n,found in sorted(items.items())]))
    return {"schema":"sentinel.line-coverage-union.v1","report_sha256":sorted(seen),"files":files,
            "coverage":{"covered":sum(x["covered"] for x in files),"instrumented":sum(x["instrumented"] for x in files)}}


def lcov(report):
    for f in report["files"]:
        yield "TN:"
        yield "SF:"+f["filename"]
        for row in f["lines"]:yield "DA:"+str(row["number"])+","+str(int(row["covered"]))
        yield "LF:"+str(f["instrumented"])
        yield "LH:"+str(f["covered"])
        yield "end_of_record"


def read(path):
    if not path.is_file():raise ValueError("expected regular report file")
    with path.open("rb") as f:return f.read(LIMIT+1)


def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("reports",type=Path,nargs="+");p.add_argument("--format",choices=("json","lcov"),default="json")
    a=p.parse_args()
    try:
        if len(a.reports)>16:raise ValueError("accepts at most 16 reports")
        out=merge(read(p) for p in a.reports)
    except (OSError,ValueError,ET.ParseError,RecursionError) as exc:
        print(f"SENTINEL: {type(exc).__name__}: {exc}",file=sys.stderr);return 2
    print(CREDIT,file=sys.stderr)
    if a.format=="json":print(json.dumps(out,indent=2))
    else:
        for row in lcov(out):print(row)
    return 0

if __name__=="__main__":raise SystemExit(main())
