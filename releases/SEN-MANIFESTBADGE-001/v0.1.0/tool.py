# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Check authorized Android merged manifest release declarations."""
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

from xml.etree import ElementTree as ET
A="{http://schemas.android.com/apk/res/android}"
FIELDS=("allowBackup","debuggable","testOnly","usesCleartextTraffic")
CONTEXT=("backupAgent","dataExtractionRules","fullBackupContent","networkSecurityConfig")
def load_manifest(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Manifest must be a regular file")
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Manifest exceeds size limit")
    txt=raw.decode("utf-8-sig")
    if "\x00" in txt or re.search(r"<!\s*(DOCTYPE|ENTITY)\b",txt,re.I):
        raise ValueError("Expected text XML without DTD or entities")
    match=re.match(r"<\?xml\s+[^?]*?encoding\s*=\s*(['\"])([^'\"]+)\1",txt,re.I)
    if match and match.group(2).lower() not in ("utf-8","utf8"):
        raise ValueError("Expected UTF-8 XML")
    return ET.fromstring(txt),sha256(raw).hexdigest()

def audit(root,policy):
    fields(policy,"schema declarations")
    if type(policy["schema"]) is not int or policy["schema"]!=1:
        raise ValueError("Expected policy schema 1")
    want=policy["declarations"]
    if not isinstance(want,dict) or not want or not want.keys()<=set(FIELDS) or any(type(v) is not bool for v in want.values()):
        raise ValueError("Expected explicit boolean policy for supported manifest attributes")
    apps=root.findall("application")
    if root.tag!="manifest" or len(apps)!=1:
        raise ValueError("Expected one direct Android application element")
    a=apps[0]; result=[]
    for k in sorted(want):
        expected="true" if want[k] else "false"
        raw=a.get(A+k)
        if raw is None:
            state="not-declared"
        elif raw not in ("true","false"):
            state="not-literal-boolean"
        elif raw!=expected:
            state="differs"
        else:
            state="matches"
        result.append(dict(attribute=k,expected=want[k],state=state))
    return dict(declarations=result,context_attributes=[k for k in CONTEXT if A+k in a.attrib],
                needs_review=sum(x["state"]!="matches" for x in result))

def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT)
    p.add_argument("manifest",type=Path); p.add_argument("policy",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        root,m_hash=load_manifest(a.manifest); policy,p_hash=read(a.policy)
        result=audit(root,policy)
    except (OSError,ValueError,ET.ParseError,RecursionError) as exc:
        print("Invalid manifest or policy: "+str(exc),file=sys.stderr)
        return 2
    result.update(manifest_sha256=m_hash,policy_sha256=p_hash)
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(bool(result["needs_review"]))

if __name__=="__main__":
    sys.exit(main())
