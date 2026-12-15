# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Compare supplied readiness snapshots across multiple offline review rounds."""
def solve(rounds):
    if type(rounds) is not list or len(rounds)<2: raise ValueError()
    prev={}
    events=[]
    for round_number,rows in enumerate(rounds):
        if type(rows) is not list: raise ValueError()
        current={}
        for row in rows:
            if type(row) is not dict or set(row)!={"id","ready"}: raise ValueError()
            name,ready=row["id"],row["ready"]
            if type(name) is not str or not name.strip() or name in current or type(ready) is not bool:
                raise ValueError()
            current[name]=ready
        if round_number:
            for name in sorted(set(prev)|set(current)):
                before,after=prev.get(name),current.get(name)
                if before!=after:events.append({"round":round_number,"id":name,"before":before,"after":after})
        prev=current
    return events

if __name__=='__main__':
    import json,sys
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
