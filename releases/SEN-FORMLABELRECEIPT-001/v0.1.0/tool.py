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
    from html.parser import HTMLParser
    fields(data,"schema documents")
    if type(data["schema"]) is not int or data["schema"]!=1: raise ValueError("Unsupported schema")
    ignored_input={"hidden","button","image","reset","submit"}
    class Evidence(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.controls=[]; self.ids=Counter(); self.labels=Counter(); self.active=None; self.text=False
            self.label_open=False; self.count=0; self.skip=0
        def handle_starttag(self,tag,attrs):
            self.count+=1
            if self.count>30000: raise ValueError("Too many tags")
            values=dict(attrs)
            if len(values)!=len(attrs): raise ValueError("Duplicate attributes")
            if tag in ("script","style","template"):
                self.skip+=1
                return
            if self.skip: return
            if "id" in values:
                key=values["id"]
                if not isinstance(key,str) or not key or any(x.isspace() for x in key):
                    raise ValueError("Invalid id")
                self.ids[key]+=1
            if tag=="label":
                if self.label_open: raise ValueError("Nested label")
                self.label_open=True; self.active=values.get("for"); self.text=False
            typ=(values.get("type") or "text").lower()
            if tag in ("textarea","select") or tag=="input" and typ not in ignored_input:
                self.controls.append(values.get("id"))
        def handle_endtag(self,tag):
            if tag in ("script","style","template"):
                self.skip=max(0,self.skip-1)
                return
            if self.skip: return
            if tag=="label" and self.label_open:
                if self.active and self.text: self.labels[self.active]+=1
                self.label_open=False; self.active=None
        def handle_startendtag(self,tag,attrs):
            self.handle_starttag(tag,attrs)
            if tag not in ("input","img","br","hr","meta","link"):
                self.handle_endtag(tag)
        def handle_data(self,text):
            if not self.skip and self.label_open and text.strip(): self.text=True
    out={}
    for r in collection(data["documents"]):
        fields(r,"id html"); k=word(r["id"]); raw=r["html"]
        if k in out or not isinstance(raw,str) or len(raw)>524288: raise ValueError("Invalid document")
        parser=Evidence(); parser.feed(raw); parser.close()
        if parser.label_open or parser.skip: raise ValueError("Unclosed label or excluded element")
        controls=set(parser.controls)
        without=sum(x is None or parser.labels[x]==0 or parser.ids[x]!=1 for x in parser.controls)
        dangling=sum(n for x,n in parser.labels.items() if x not in controls)
        out[k]={"state":"review" if without or dangling else "ready",
                "controls":len(parser.controls),"unconfirmed_explicit_labels":without,
                "labels_without_reviewed_control":dangling}
    return out

def main():
    parser=argparse.ArgumentParser(description="FormLabelReceipt: offline evidence review.")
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
