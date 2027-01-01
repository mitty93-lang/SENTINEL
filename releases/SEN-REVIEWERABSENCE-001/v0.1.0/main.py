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
    from itertools import combinations
    from collections import Counter
    if type(data)!=dict or set(data)!={'rows','absent'}:
        raise ValueError
    rows,k=data['rows'],data['absent']
    if type(rows)!=list or len(rows)>500 or type(k)!=int:
        raise ValueError
    base=singles(rows)
    labels=sorted({r[1] for r in rows})
    if not 0<=k<=len(labels)<=16:raise ValueError
    hist=Counter()
    worst=base+1
    for lost in combinations(labels,k):
        size=singles([r for r in rows if r[1] not in lost])
        hist[size]+=1
        if size<worst:
            worst=size
            example=list(lost)
    return dict(histogram=[[s,hist[s]] for s in sorted(hist)],worst_example=example)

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
