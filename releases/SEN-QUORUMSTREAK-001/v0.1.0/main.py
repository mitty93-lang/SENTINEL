# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,sys
def solve(rounds):
    if type(rounds) is not list: raise ValueError()
    longest, current = {}, {}
    for snapshot in rounds:
        if type(snapshot) is not dict or any(type(k) is not str or not k or type(v) is not bool for k,v in snapshot.items()):
            raise ValueError()
        current={key:current.get(key,0)+1 if ready else 0 for key,ready in snapshot.items()}
        for key, streak in current.items():
            longest[key]=max(longest.get(key,0),streak)
    return {key:{"current":current.get(key,0),"longest":longest[key]} for key in sorted(longest)}

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
    try:print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
