# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Check effective OpenAPI 3.0 operation authentication against local policy fixtures."""
import argparse,json,re,sys
from pathlib import Path
CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
METHODS=set("get put post delete options head patch trace".split())
PATH_KEYS={"summary","description","servers","parameters"}


def obj(v,name):
    if not isinstance(v,dict):raise ValueError(f"{name} must be an object")
    return v


def unique(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON field: "+k)
        out[k]=v
    return out


def auth(reqs,schemes,context):
    if not isinstance(reqs,list):raise ValueError(f"{context}: security must be an array")
    optional=not reqs
    for row in reqs:
        obj(row,"security requirement")
        if not row:optional=True
        for scheme,scopes in row.items():
            spec=schemes.get(scheme)
            if spec is None:raise ValueError(f"{context}: unknown security scheme")
            if not isinstance(scopes,list) or not all(isinstance(x,str) for x in scopes):
                raise ValueError(f"{context}: security scopes must be strings in an array")
            if scopes and spec.get("type") not in ("oauth2","openIdConnect"):
                raise ValueError(f"{context}: scopes require OAuth2 or OpenID Connect")
    return "public" if optional else "required"


def evaluate(doc,policy):
    obj(doc,"OpenAPI");obj(policy,"policy")
    if not isinstance(doc.get("openapi"),str) or not re.fullmatch(r"3\.0\.\d+",doc["openapi"]):
        raise ValueError("only OpenAPI 3.0.x is supported")
    info=obj(doc.get("info"),"info")
    if not all(isinstance(info.get(k),str) and info[k].strip() for k in ("title","version")):
        raise ValueError("info requires title and version")
    comp=obj(doc.get("components",{}),"components")
    schemes=obj(comp.get("securitySchemes",{}),"securitySchemes")
    for k,v in schemes.items():
        obj(v,"security scheme")
        if "$ref" in v or v.get("type") not in ("apiKey","http","oauth2","openIdConnect"):
            raise ValueError("unresolved or unsupported security scheme: "+k)
    root=auth(doc.get("security",[]),schemes,"root")
    operations={}
    for path,item in obj(doc.get("paths"),"paths").items():
        if path.startswith("x-"):continue
        if not path.startswith("/"):raise ValueError("path key must start with /")
        for method,operation in obj(item,"path item").items():
            if method in PATH_KEYS or method.startswith("x-"):continue
            if method not in METHODS:raise ValueError("unsupported or unresolved path item key: "+method)
            obj(operation,"operation")
            key=method.upper()+" "+path
            responses=obj(operation.get("responses"),"responses")
            if not responses:raise ValueError(key+": responses must not be empty")
            operations[key]=auth(operation["security"],schemes,key) if "security" in operation else root
    if not operations:raise ValueError("no supported operations")
    if type(policy.get("require_coverage",True)) is not bool:raise ValueError("require_coverage must be boolean")
    expected=obj(policy.get("operations"),"policy operations")
    if not expected or any(not isinstance(v,str) or v not in ("public","required") for v in expected.values()):
        raise ValueError("policy operations must declare public or required")
    rows=[]
    for key in sorted(operations.keys() | expected.keys()):
        actual,want=operations.get(key),expected.get(key)
        status=("fixture_operation_missing" if actual is None else
                "missing_fixture" if want is None and policy.get("require_coverage",True) else
                "not_checked" if want is None else "match" if actual==want else "mismatch")
        rows.append({"operation":key,"declared":actual,"expected":want,"status":status})
    issues=sum(r["status"] not in ("match","not_checked") for r in rows)
    return {"passed":issues==0,"issues":issues,"operations":rows}


def read(p):
    if not p.is_file() or p.stat().st_size>8*1024*1024:raise ValueError("expected local JSON up to 8 MiB")
    return json.loads(p.read_text(encoding="utf-8-sig"),object_pairs_hook=unique)


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("openapi",type=Path);p.add_argument("policy",type=Path)
    a=p.parse_args()
    try:r=evaluate(read(a.openapi),read(a.policy))
    except (OSError,ValueError,RecursionError) as e:
        print(f"policy input error: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True))
    return 0 if r["passed"] else 1


if __name__=="__main__":
    sys.exit(main())
