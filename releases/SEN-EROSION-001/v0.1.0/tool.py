# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Measure detector outcomes from local labeled observations."""
import argparse,csv,json,sys
from collections import defaultdict
from pathlib import Path

CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
FIELDS={"case_id","detector","expected","observed"}


def evaluate(stream):
    rd=csv.DictReader(stream,strict=True)
    if not rd.fieldnames or len(rd.fieldnames)!=4 or set(rd.fieldnames)!=FIELDS:
        raise ValueError("expected case_id, detector, expected, observed")
    seen=set()
    detectors=defaultdict(lambda:dict(tp=0,tn=0,fp=0,fn=0))
    errors=[]
    for r in rd:
        if len(seen)>=100000:
            raise ValueError("row limit exceeded")
        if None in r or any(r[k] is None for k in FIELDS):
            raise ValueError(f"malformed row {rd.line_num}")
        case,det=(r[k].strip() for k in ("case_id","detector"))
        exp,obs=(r[k].strip() for k in ("expected","observed"))
        if not case or not det or len(case)>160 or len(det)>160 or exp not in ("0","1") or obs not in ("0","1"):
            raise ValueError(f"invalid row {rd.line_num}")
        if (det,case) in seen:
            raise ValueError(f"duplicate case for detector at row {rd.line_num}")
        seen.add((det,case))
        code={("1","1"):"tp",("0","0"):"tn",("0","1"):"fp",("1","0"):"fn"}[exp,obs]
        detectors[det][code]+=1
        if code in ("fp","fn"):
            errors.append({"case_id":case,"detector":det,"classification":code})
    if not seen:
        raise ValueError("no evaluated cases")
    def ratio(a,b):
        return a/b if b else None
    out={}
    for key,c in detectors.items():
        out[key]={**c,"precision":ratio(c["tp"],c["tp"]+c["fp"]),
                  "recall":ratio(c["tp"],c["tp"]+c["fn"]),
                  "false_positive_rate":ratio(c["fp"],c["fp"]+c["tn"])}
    return {"observations":len(seen),"detectors":out,"mismatches":errors}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv",type=Path)
    p.add_argument("--fail-on-mismatch",action="store_true")
    a=p.parse_args()
    try:
        if not a.csv.is_file() or a.csv.stat().st_size>16*1024*1024:
            raise ValueError("expected a regular CSV file up to 16 MiB")
        with a.csv.open(encoding="utf-8-sig",newline="") as f:
            result=evaluate(f)
    except (OSError,ValueError,csv.Error) as e:
        print(f"invalid input: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return int(a.fail_on_mismatch and bool(result["mismatches"]))


if __name__=="__main__":
    sys.exit(main())
