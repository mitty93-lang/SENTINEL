# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Report defensive control checks from previously generated JUnit XML."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys
from xml.etree import ElementTree as ET
from collections import defaultdict, Counter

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
    return raw.decode("utf-8-sig"), sha256(raw).hexdigest()

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

def label(v):
    return word(v,r"[ -~]{1,256}")
def reconcile(policy,xml):
    fields(policy,"schema checks")
    if type(policy["schema"]) is not int or policy["schema"]!=1:
        raise ValueError("Expected schema 1")
    if not isinstance(policy["checks"],list) or not 1<=len(policy["checks"])<=20000:
        raise ValueError("Expected 1 to 20000 check mappings")
    selected={}
    ids=set()
    for r in policy["checks"]:
        fields(r,"control check classname name")
        cid,check=word(r["control"]),word(r["check"])
        k=label(r["classname"]),label(r["name"])
        if k in selected or check in ids:
            raise ValueError("Duplicate check ID or JUnit testcase mapping")
        selected[k]=cid,check
        ids.add(check)
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)",xml,re.I) or "\0" in xml:
        raise ValueError("XML declarations for doctypes or entities are not supported")
    declaration=re.match(r"\s*<\?xml\b[^?]*\?>",xml)
    if declaration:
        encoding=re.search(r'''encoding\s*=\s*['"]([^'"]+)''',declaration[0],re.I)
        if encoding and encoding[1].lower()!="utf-8":
            raise ValueError("Only UTF-8 XML is supported")
    root=ET.fromstring(xml)
    if root.tag not in ("testsuites","testsuite"):
        raise ValueError("Expected a non-namespaced JUnit root")
    results=defaultdict(list)
    pending=[(root,0)]
    suite_metadata={"properties","system-out","system-err"}
    untracked=0
    total=0
    while pending:
        node,level=pending.pop()
        if level>32:
            raise ValueError("JUnit suite nesting exceeds 32")
        for child in node:
            if child.tag in ("testsuite","testsuites"):
                pending.append((child,level+1))
            elif child.tag=="testcase":
                total+=1
                if total>50000:
                    raise ValueError("JUnit file exceeds 50000 testcase elements")
                k=(child.get("classname"),child.get("name"))
                if k not in selected:
                    untracked+=1
                    continue
                tags={part.tag for part in child}
                if "failure" in tags or "error" in tags:
                    outcome="failed"
                elif tags & {"flakyFailure","flakyError","rerunFailure","rerunError"}:
                    outcome="retry_evidence"
                elif "skipped" in tags:
                    outcome="skipped"
                elif tags-suite_metadata:
                    outcome="unknown_evidence"
                else:
                    outcome="passed"
                results[k].append(outcome)
            elif child.tag not in suite_metadata:
                raise ValueError("Unsupported JUnit suite structure")
    groups=defaultdict(list)
    for k,(cid,check) in sorted(selected.items()):
        rr=results.get(k,[])
        status="missing" if not rr else rr[0] if len(rr)==1 else "ambiguous_duplicate"
        groups[cid].append({"check":check,"status":status})
    controls=[{"control":cid,"status":"pass" if all(r["status"]=="passed" for r in checks) else "review",
               "checks":sorted(checks,key=lambda r:r["check"])} for cid,checks in sorted(groups.items())]
    return {"schema":1,"status":"pass" if all(r["status"]=="pass" for r in controls) else "review",
            "results":dict(sorted(Counter(r["status"] for checks in groups.values() for r in checks).items())),
            "unmapped_testcases":untracked,"controls":controls}
def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("policy",type=Path)
    p.add_argument("results",type=Path)
    args=p.parse_args()
    try:
        policy,a=read(args.policy)
        xml,b=read(args.results)
        report=reconcile(json.loads(policy,object_pairs_hook=pairs),xml)
    except (OSError,ValueError,ET.ParseError,RecursionError) as e:
        print("CheckReceipt input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    report["input_sha256"]={"policy":a,"results":b}
    print(json.dumps(report,indent=2,sort_keys=True))
    return int(report["status"]!="pass")
if __name__=="__main__":
    sys.exit(main())
