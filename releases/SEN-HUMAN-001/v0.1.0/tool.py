# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Render and score clearly labeled, offline security tabletop exercises."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,31}")


def unique(fields):
    out={}
    for k,v in fields:
        if k in out:
            raise ValueError("duplicate JSON field")
        out[k]=v
    return out


def load(path):
    maximum=2*1024*1024
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as f:
        raw=f.read(maximum+1)
    if len(raw)>maximum:
        raise ValueError("input exceeds 2 MiB")
    return json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)


def text_ok(s,maxlen):
    return isinstance(s,str) and bool(s.strip()) and len(s)<=maxlen and all(ch.isprintable() or ch=="\n" for ch in s)


def bank_index(bank):
    if not isinstance(bank,list) or not 1<=len(bank)<=500:
        raise ValueError("exercise bank must contain 1–500 entries")
    index={}
    for row in bank:
        if not isinstance(row,dict) or set(row)!={"id","topic","scenario","choices","answer","feedback"}:
            raise ValueError("invalid exercise structure")
        i=row["id"]
        if not isinstance(i,str) or not ID.fullmatch(i) or i in index:
            raise ValueError("invalid or duplicate exercise ID")
        if (not text_ok(row["topic"],60) or not text_ok(row["scenario"],2000)
            or not text_ok(row["feedback"],2000)):
            raise ValueError("invalid exercise text")
        choices=row["choices"]
        if (not isinstance(choices,dict) or not 2<=len(choices)<=6 or
            any(not ID.fullmatch(k) or not text_ok(v,500) for k,v in choices.items()) or
            not isinstance(row["answer"],str) or row["answer"] not in choices):
            raise ValueError("invalid choices or answer key")
        index[i]=row
    return index


def render(bank,topic=None):
    index=bank_index(bank)
    rows=[{k:row[k] for k in ("id","topic","scenario","choices")}
          for _,row in sorted(index.items()) if topic is None or row["topic"].casefold()==topic.casefold()]
    if not rows:
        raise ValueError("no exercises for the requested topic")
    return {"schema":"sentinel.tabletop-exercise.v1","label":"FICTIONAL TRAINING EXERCISE","exercises":rows}


def score(bank,answers,topic=None):
    evidence=render(bank,topic)
    eligible={row["id"]:row for row in evidence["exercises"]}
    if not isinstance(answers,dict) or not answers or not all(k in eligible and isinstance(v,str) and v in eligible[k]["choices"] for k,v in answers.items()):
        raise ValueError("answers must contain known exercise and choice IDs")
    key=bank_index(bank)
    results=[]
    for i in eligible:
        outcome="unanswered" if i not in answers else "correct" if answers[i]==key[i]["answer"] else "incorrect"
        item={"id":i,"outcome":outcome}
        if outcome!="unanswered":
            item["feedback"]=key[i]["feedback"]
        results.append(item)
    digest=hashlib.sha256(json.dumps(evidence,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return {"schema":"sentinel.tabletop-score.v1","exercise_sha256":digest,
            "correct":sum(r["outcome"]=="correct" for r in results),"total":len(results),"results":results}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank",type=Path)
    p.add_argument("--topic")
    p.add_argument("--score",type=Path,metavar="ANSWERS")
    a=p.parse_args()
    try:
        b=load(a.bank)
        report=render(b,a.topic) if a.score is None else score(b,load(a.score),a.topic)
    except (ValueError,OSError,RecursionError) as exc:
        print(f"exercise rejected: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,ensure_ascii=True,indent=2))
    return 0

if __name__=="__main__":
    sys.exit(main())
