# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def singles(rows):
    if type(rows) is not list or len(rows)>10000:
        raise ValueError
    edges={}
    for pair in rows:
        if type(pair) is not list or len(pair)!=2 or not all(type(s) is str and 0<len(s)<=100 and s.isascii() and s.isprintable() and s==s.strip() for s in pair):
            raise ValueError
        edges.setdefault(pair[0],set()).add(pair[1])
    if len(edges)>500:
        raise ValueError
    owner={}
    def augment(a,seen):
        for b in sorted(edges[a]):
            if b in seen:
                continue
            seen.add(b)
            if b not in owner or augment(owner[b],seen):
                owner[b]=a
                return True
        return False
    for a in sorted(edges):
        augment(a,set())
    return len(owner)

def solve(data):
    from fractions import Fraction
    from math import prod
    from collections import Counter
    if type(data)!=dict or set(data)!={'rows','present'}:raise ValueError()
    rows,p=data['rows'],data['present']
    if type(rows)!=list or len(rows)>500 or type(p)!=dict or len(p)>14:raise ValueError()
    singles(rows)
    if set(p)!={r[1] for r in rows} or any(type(x)!=int or not 0<=x<=100 for x in p.values()):raise ValueError()
    hist=Counter()
    for mask in range(1<<len(p)):
        live={label for i,label in enumerate(p) if mask>>i&1}
        weight=prod(x if label in live else 100-x for label,x in p.items())
        if weight:hist[singles([r for r in rows if r[1] in live])]+=weight
    total=100**len(p)
    return dict(distribution=[[k,str(Fraction(v,total))] for k,v in sorted(hist.items())],
                mean=str(Fraction(sum(k*v for k,v in hist.items()),total)))

def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError
    return dict(pairs)

if __name__=='__main__':
    import json
    try:
        raw=sys.stdin.buffer.read(8388609)
        if len(raw)>8388608:
            raise ValueError
        print(json.dumps(solve(json.loads(raw.decode('utf8'),object_pairs_hook=unique))))
    except (ValueError,RecursionError):
        print('Invalid input. See README.md for allowed values.',file=sys.stderr)
        sys.exit(2)
