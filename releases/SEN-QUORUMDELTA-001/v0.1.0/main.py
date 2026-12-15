# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,sys

def solve(data):
    before, after = data
    def index(report):
        if type(report) is not list: raise ValueError()
        result = {}
        for row in report:
            if type(row) is not dict or set(row) != {"id", "ready"}: raise ValueError()
            name, ready = row["id"], row["ready"]
            if type(name) is not str or not name.strip() or type(ready) is not bool or name in result:
                raise ValueError()
            result[name] = ready
        return result
    old,new=index(before),index(after)
    return {"regressed":sorted(k for k in old.keys() & new.keys() if old[k] and not new[k]),
            "improved":sorted(k for k in old.keys() & new.keys() if new[k] and not old[k]),
            "removed":sorted(old.keys()-new.keys()), "added":sorted(new.keys()-old.keys())}

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError): sys.exit(2)
