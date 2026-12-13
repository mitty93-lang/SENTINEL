# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Audit declared OpenAPI response contracts from local JSON."""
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

METHODS={"get","put","post","delete","options","head","patch","trace"}
def obj(value,label):
    if not isinstance(value,dict):
        raise ValueError(f"Invalid {label}")
    return value

def resolve(value,components,kind):
    visited=set()
    while isinstance(value,dict) and "$ref" in value:
        ref=value["$ref"]
        match=re.fullmatch(r"#/components/"+kind+r"/([A-Za-z0-9._-]{1,128})",ref) if isinstance(ref,str) else None
        if not match:
            return None,"unsupported-reference"
        key=match.group(1)
        if key in visited:
            return None,"reference-cycle"
        if len(visited)>=64:
            return None,"reference-depth"
        visited.add(key)
        value=components.get(key)
        if value is None:
            return None,"missing-reference"
    return value,None

def review(spec,policy):
    spec=obj(spec,"OpenAPI object")
    version=spec.get("openapi")
    if not isinstance(version,str) or not re.fullmatch(r"3\.[01]\.[0-9]+",version):
        raise ValueError("Expected OpenAPI 3.0.x or 3.1.x")
    paths=obj(spec.get("paths",{}),"paths")
    components=obj(spec.get("components",{}),"components")
    res_components=obj(components.get("responses",{}),"response component registry")
    sch_components=obj(components.get("schemas",{}),"schema component registry")
    if len(paths)>25000:
        raise ValueError("Too many paths")
    operations={}
    for path,item in paths.items():
        if path.startswith("x-"):
            continue
        if not path.startswith("/"):
            raise ValueError("Invalid path key")
        for method,op in obj(item,"path item").items():
            if method not in METHODS:
                continue
            op=obj(op,"operation")
            if "operationId" not in op:
                continue
            oid=word(op["operationId"],r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}")
            if oid in operations:
                raise ValueError("Duplicate operationId")
            operations[oid]=(method,obj(op.get("responses",{}),"response registry"))
    fields(policy,"schema checks")
    if type(policy["schema"]) is not int or policy["schema"]!=1:
        raise ValueError("Expected policy schema 1")
    checks=policy["checks"]
    if not isinstance(checks,list) or not 1<=len(checks)<=20000:
        raise ValueError("Expected 1–20000 checks")
    seen=set(); result=[]
    for row in checks:
        fields(row,"operation_id method status media require_schema")
        oid=word(row["operation_id"],r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}")
        method=row["method"]; status=word(row["status"],r"[1-5][0-9]{2}")
        media=None if row["media"] is None else word(row["media"],r"[a-z0-9][a-z0-9.+_-]{0,63}/[a-z0-9][a-z0-9.+_-]{0,63}")
        require=row["require_schema"]
        if not isinstance(method,str) or method not in METHODS or type(require) is not bool or (require and not media):
            raise ValueError("Invalid method or media constraint")
        k=oid,method,status,media
        if k in seen:
            raise ValueError("Duplicate contract check")
        seen.add(k); issues=[]
        if oid not in operations:
            issues.append("missing-operation")
        elif operations[oid][0]!=method:
            issues.append("method-mismatch")
        elif status not in operations[oid][1]:
            issues.append("missing-exact-status")
        else:
            response,ref_issue=resolve(operations[oid][1][status],res_components,"responses")
            if ref_issue:
                issues.append("response-"+ref_issue)
            else:
                response=obj(response,"response")
                if not isinstance(response.get("description"),str) or not response["description"].strip():
                    issues.append("missing-description")
                if media is not None:
                    content=obj(response.get("content",{}),"response content")
                    if media not in content:
                        issues.append("missing-exact-media")
                    elif require:
                        schema=obj(content[media],"media object").get("schema")
                        schema,ref_issue=resolve(schema,sch_components,"schemas")
                        if ref_issue:
                            issues.append("schema-"+ref_issue)
                        elif schema is None or not (isinstance(schema,dict) or (version.startswith("3.1.") and type(schema) is bool)):
                            issues.append("missing-schema")
        result.append(dict(operation_id=oid,method=method,status=status,media=media,issues=issues))
    return dict(checks=sorted(result,key=lambda r:(r["operation_id"],r["method"],r["status"],r["media"] or "")),
                passed=sum(not r["issues"] for r in result),needs_review=sum(bool(r["issues"]) for r in result))

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("api",type=Path); p.add_argument("policy",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        api,api_hash=read(a.api); policy,p_hash=read(a.policy)
        r=review(api,policy)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"Invalid input: {exc}",file=sys.stderr)
        return 2
    r.update(spec_sha256=api_hash,policy_sha256=p_hash)
    print(json.dumps(r,sort_keys=True,indent=2))
    return int(bool(r["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
