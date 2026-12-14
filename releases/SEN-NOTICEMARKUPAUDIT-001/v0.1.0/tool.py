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
    fields(data,"policy documents")
    policy={}
    for p in collection(data["policy"]):
        fields(p,"notice language required_ids")
        k=word(p["notice"]); lang=word(p["language"],r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8}){0,3}")
        ids=[word(x) for x in collection(p["required_ids"])]
        if k in policy or len(set(ids))!=len(ids): raise ValueError("Duplicate notice or section requirement")
        policy[k]=(lang.lower(),set(ids))
    class Evidence(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.ids=Counter()
            self.langs=[]
            self.titles=0
            self.title_open=False
            self.title_text=False
        def handle_starttag(self,tag,attrs):
            keys=dict(attrs)
            if len(keys)!=len(attrs): raise ValueError("Duplicate attribute")
            if "id" in keys and keys["id"]: self.ids[keys["id"]]+=1
            if tag=="html": self.langs.append((keys.get("lang") or "").lower())
            if tag=="title": self.title_open=True; self.titles+=1
        def handle_endtag(self,tag):
            if tag=="title": self.title_open=False
        def handle_data(self,text):
            if self.title_open and text.strip(): self.title_text=True
    out={}
    for d in collection(data["documents"]):
        fields(d,"notice html")
        k=word(d["notice"]); html=d["html"]
        if k not in policy or k in out or not isinstance(html,str) or len(html)>1024*1024: raise ValueError("Invalid document")
        e=Evidence(); e.feed(html); e.close()
        lang,ids=policy[k]; issues=[]
        if e.langs!=[lang]: issues.append("document_language_mismatch")
        if e.titles!=1 or not e.title_text or e.title_open: issues.append("title_missing_or_invalid")
        missing=sorted(i for i in ids if not e.ids[i])
        duplicate=sorted(i for i in ids if e.ids[i]>1)
        if missing: issues.append("required_section_missing")
        if duplicate: issues.append("required_section_ambiguous")
        out[k]={"state":"review" if issues else "ready","issues":issues,"missing_ids":missing,"duplicate_ids":duplicate}
    for k in policy.keys()-out.keys(): out[k]={"state":"review","issues":["notice_missing"]}
    return out

def main():
    parser=argparse.ArgumentParser(description="Compare administrative application access declarations with approved operation rules.")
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
