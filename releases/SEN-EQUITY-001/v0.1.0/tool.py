# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare declared coverage and costs across assessment options."""
import argparse
import csv
import io
import json
from pathlib import Path
import re
import sys
from fractions import Fraction

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
NUM = re.compile(r"(?:0|[1-9][0-9]{0,11})")
HEADER = ["option","control","status","cost_minor","currency"]


def compare(text):
    rows = csv.reader(io.StringIO(text,newline=""),strict=True)
    if next(rows,None) != HEADER:
        raise ValueError("expected CSV headers: "+",".join(HEADER))
    options = {}
    currency = None
    for row in rows:
        if len(row) != 5:
            raise ValueError(f"wrong number of fields on line {rows.line_num}")
        name, ctl, status, cost, unit = row
        if not ID.fullmatch(name) or not ID.fullmatch(ctl):
            raise ValueError(f"invalid option or control ID on line {rows.line_num}")
        if status not in {"covered","not_covered","not_assessed"} or not NUM.fullmatch(cost) or not re.fullmatch("[A-Z]{3}",unit):
            raise ValueError(f"invalid status, cost or currency on line {rows.line_num}")
        if currency is None:
            currency = unit
        if currency != unit:
            raise ValueError("mixed currencies cannot be compared")
        records = options.setdefault(name,{})
        if ctl in records:
            raise ValueError(f"duplicate option/control pair on line {rows.line_num}")
        records[ctl] = status, int(cost)
    if len(options) < 2:
        raise ValueError("comparison requires at least two options")
    controls = set().union(*(set(records) for records in options.values()))
    if any(records.keys() != controls for records in options.values()):
        raise ValueError("options must enumerate the same controls; mark missing evidence not_assessed")
    summary = []
    for name, records in sorted(options.items()):
        covered = sorted(k for k,v in records.items() if v[0]=="covered")
        unassessed = sorted(k for k,v in records.items() if v[0]=="not_assessed")
        cost = sum(v[1] for v in records.values())
        summary.append(dict(option=name,covered=covered,not_assessed=unassessed,
                            not_covered=sorted(controls-set(covered)-set(unassessed)),
                            cost_minor=cost,cost_per_covered_minor=str(Fraction(cost,len(covered))) if covered else None))
    return dict(schema="sentinel.assessment-comparison.v1",control_count=len(controls),currency=currency,options=summary)


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("assessment_csv",type=Path)
    a=p.parse_args()
    try:
        if not a.assessment_csv.is_file():
            raise ValueError("input must be a regular file")
        cap=4*1024*1024
        with a.assessment_csv.open("rb") as f:
            raw=f.read(cap+1)
        if len(raw)>cap:
            raise ValueError("input exceeds 4 MiB")
        result=compare(raw.decode("utf-8-sig"))
    except (OSError, ValueError, csv.Error) as e:
        print(f"comparison rejected: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
