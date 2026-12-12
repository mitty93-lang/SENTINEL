# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Evaluate active Android permission declarations against a policy fixture."""
import argparse,json,re,sys
from pathlib import Path
import xml.etree.ElementTree as ET

CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
NS="{http://schemas.android.com/apk/res/android}"


class NoDTD(ET.TreeBuilder):
    def doctype(self,*_):raise ValueError("DOCTYPE is not supported")


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate JSON key: "+k)
        d[k]=v
    return d


def valid_name(n):
    return isinstance(n,str) and len(n)<=255 and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+",n)


def permissions(raw,sdk):
    if type(sdk) is not int or not 1<=sdk<=1000:raise ValueError("sdk must be an integer from 1 to 1000")
    root=ET.fromstring(raw,parser=ET.XMLParser(target=NoDTD()))
    package=root.get("package")
    if root.tag!="manifest" or not valid_name(package):raise ValueError("expected a merged Android manifest with a package name")
    selected=set();ignored=set()
    for elem in root:
        if elem.tag not in ("uses-permission","uses-permission-sdk-23","uses-permission-sdk-m"):
            if elem.tag.startswith("uses-permission"):raise ValueError("unsupported permission declaration")
            continue
        name=elem.get(NS+"name")
        if not valid_name(name):raise ValueError("permission declaration requires a concrete Android name")
        maxsdk=elem.get(NS+"maxSdkVersion")
        if maxsdk is not None and not re.fullmatch(r"[1-9][0-9]{0,3}",maxsdk):raise ValueError("invalid maxSdkVersion")
        min_sdk=1 if elem.tag=="uses-permission" else 23
        if sdk>=min_sdk and (maxsdk is None or sdk<=int(maxsdk)):selected.add(name)
        else:ignored.add(name)
    return package,selected,ignored-selected


def evaluate(raw,policy):
    if not isinstance(policy,dict) or policy.get("schema")!="sentinel.android-permissions.v1":
        raise ValueError("invalid policy schema")
    vals={}
    for key in ("allowed","required"):
        a=policy.get(key)
        if not isinstance(a,list) or not all(valid_name(n) for n in a) or len(a)!=len(set(a)):
            raise ValueError("invalid permission list: "+key)
        vals[key]=set(a)
    if not vals["required"]<=vals["allowed"]:raise ValueError("required permissions must also be allowed")
    pkg,selected,ignored=permissions(raw,policy.get("sdk"))
    unexpected=sorted(selected-vals["allowed"]);missing=sorted(vals["required"]-selected)
    return {"package":pkg,"sdk":policy["sdk"],"passed":not (unexpected or missing),
            "active":sorted(selected),"inactive":sorted(ignored),"unexpected":unexpected,"missing_required":missing}


def read(path):
    if not path.is_file() or path.stat().st_size>2*1024*1024:raise ValueError("expected local file up to 2 MiB")
    return path.read_bytes()


def main():
    print(CREDIT,file=sys.stderr);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("policy",type=Path);a=p.parse_args()
    try:r=evaluate(read(a.manifest),json.loads(read(a.policy).decode("utf-8-sig"),object_pairs_hook=unique))
    except (OSError,ValueError,ET.ParseError,RecursionError) as e:
        print(f"invalid input: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True))
    return 0 if r["passed"] else 1


if __name__=="__main__":
    sys.exit(main())
