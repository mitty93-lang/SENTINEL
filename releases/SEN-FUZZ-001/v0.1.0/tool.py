# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Run bounded conformance checks on the bundled toy color-tile parser."""
import argparse
from itertools import product
import json
import re
import sys

CREDIT="Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
COLORS=("amber","cyan","violet")
SHAPES=("circle","square","triangle")
FORMAT=re.compile(r"(amber|cyan|violet):(circle|square|triangle):([0-9])")


def parse(literal):
    if not isinstance(literal,str) or len(literal)>20:
        raise ValueError("invalid tile record")
    match=FORMAT.fullmatch(literal)
    if match is None:
        raise ValueError("invalid tile record")
    color,shape,count=match.groups()
    return color,shape,int(count)


def render(color,shape,count):
    if color not in COLORS or shape not in SHAPES or type(count) is not int or not 0<=count<=9:
        raise ValueError("invalid tile fields")
    return f"{color}:{shape}:{count}"


NEGATIVE=("", "cyan:square", "cyan:square:10", " cyan:square:1", "cyan:star:1",
          "blue:square:1", "cyan:square:1 ", "amber,square,0", "amber:circle:01")


def run():
    failures=[]
    accepted=rejected=0
    for expected in product(COLORS,SHAPES,range(10)):
        literal=f"{expected[0]}:{expected[1]}:{expected[2]}"
        try:
            actual=parse(literal)
            if actual!=expected or render(*actual)!=literal:
                failures.append("round-trip:"+literal)
            else:
                accepted+=1
        except ValueError:
            failures.append("rejected:"+literal)
    for i,literal in enumerate(NEGATIVE,1):
        try:
            parse(literal)
            failures.append("accepted-invalid-case:"+str(i))
        except ValueError:
            rejected+=1
    return {"schema":"sentinel.toy-tile-conformance.v1","valid_cases":90,"invalid_cases":len(NEGATIVE),
            "valid_round_trips":accepted,"expected_rejections":rejected,"failures":failures,"passed":not failures}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.parse_args()
    out=run()
    print(json.dumps(out,sort_keys=True))
    return 0 if out["passed"] else 1

if __name__=="__main__":
    sys.exit(main())
