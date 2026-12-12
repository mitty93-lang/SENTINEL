# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Chart paired pre/post training outcomes from aggregate cohort counts."""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ATTR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
FIELDS=("fail_fail","fail_pass","pass_fail","pass_pass")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,47}")
SIZE=256*1024


def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(path):
    if not path.is_file(): raise ValueError("input must be a regular file")
    with path.open("rb") as f: raw=f.read(SIZE+1)
    if len(raw)>SIZE: raise ValueError("input exceeds 256 KiB")
    return json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique)


def percent(num,n):
    return (Decimal(100)*num/n).quantize(Decimal("0.1"),rounding=ROUND_HALF_UP)


def summarize(d,minimum):
    if not isinstance(d,dict) or d.keys()!={"cohorts"} or not isinstance(d["cohorts"],list) or not 1<=len(d["cohorts"])<=50:
        raise ValueError("expected 1–50 cohort rows")
    if not 10<=minimum<=10000: raise ValueError("minimum cohort must be 10–10,000")
    seen=set();rows=[]
    for row in d["cohorts"]:
        if not isinstance(row,dict) or row.keys()!={"cohort",*FIELDS}: raise ValueError("invalid aggregate row")
        name=row["cohort"]
        if not isinstance(name,str) or NAME.fullmatch(name) is None or name!=name.strip() or name.casefold() in seen:
            raise ValueError("invalid or duplicate cohort label")
        seen.add(name.casefold())
        x=[row[k] for k in FIELDS]
        if any(type(v) is not int or not 0<=v<=1000000 for v in x): raise ValueError("invalid count")
        n=sum(x)
        if n<minimum:
            rows.append({"cohort":name,"suppressed":True})
            continue
        ff,fp,pf,pp=x
        rows.append({"cohort":name,"suppressed":False,"matched":n,"pre_pass_percent":str(percent(pf+pp,n)),
                     "post_pass_percent":str(percent(fp+pp,n)),"change_percentage_points":str(percent(fp-pf,n))})
    return {"schema":"sentinel.training-outcome-cohorts.v1","attribution":ATTR,
            "minimum_matched":minimum,"cohorts":sorted(rows,key=lambda a:a["cohort"].casefold())}


def svg_node(parent,tag,value=None,**attrs):
    node=ET.SubElement(parent,tag,{k.replace("_","-"):str(v) for k,v in attrs.items()})
    node.text=value
    return node


def render(report):
    rows=report["cohorts"]
    h=120+90*len(rows)
    root=ET.Element("svg",{"xmlns":"http://www.w3.org/2000/svg","width":"900","height":str(h),
                         "viewBox":f"0 0 900 {h}","role":"img","aria-labelledby":"title description"})
    svg_node(root,"title","Matched training outcome comparison",id="title")
    svg_node(root,"desc","Pre/post pass rates and percentage-point changes. Suppressed cohorts show no counts.",id="description")
    svg_node(root,"rect",x=0,y=0,width=900,height=h,fill="#fafbfe")
    svg_node(root,"text","Training outcomes · matched cohort",x=24,y=34,font_size=23,fill="#14213d")
    svg_node(root,"text","Blue: pre-training · Green: post-training · fixed 0–100% scale",x=24,y=57,
             font_size=13,fill="#334155")
    for j,r in enumerate(rows):
        y=85+90*j
        svg_node(root,"text",r["cohort"],x=24,y=y,font_size=15,fill="#14213d")
        if r["suppressed"]:
            svg_node(root,"text","Suppressed: below the minimum matched cohort size",x=24,y=y+27,
                     font_size=14,fill="#475569")
            continue
        for v,dy,c,label in (("pre_pass_percent",11,"#3154a4","Pre"),("post_pass_percent",34,"#007866","Post")):
            p=Decimal(r[v]); yy=y+dy
            svg_node(root,"rect",x=65,y=yy,width=500,height=13,fill="#e0e7f0")
            svg_node(root,"rect",x=65,y=yy,width=p*5,height=13,fill=c)
            svg_node(root,"text",label,x=24,y=yy+11,font_size=13,fill="#14213d")
            svg_node(root,"text",f"{p}%",x=576,y=yy+11,font_size=13,fill="#14213d")
        svg_node(root,"text",f"{r['change_percentage_points']} pp · {r['matched']} matched",x=664,y=y+35,
                 font_size=14,fill="#14213d")
    svg_node(root,"text",ATTR,x=24,y=h-14,font_size=12,fill="#334155")
    ET.indent(root)
    return ET.tostring(root,encoding="utf-8",xml_declaration=True)+b"\n"


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cohorts",type=Path);p.add_argument("--minimum-matched",type=int,default=10)
    p.add_argument("--format",choices=("svg","json"),default="svg")
    a=p.parse_args()
    try:
        report=summarize(read(a.cohorts),a.minimum_matched)
    except (OSError,ValueError,RecursionError) as err:
        print("training outcomes:",err,file=sys.stderr)
        return 2
    if a.format=="json":
        print(json.dumps(report,indent=2))
    else:
        sys.stdout.buffer.write(render(report))
    return 0


if __name__=="__main__":
    sys.exit(main())
