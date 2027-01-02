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

def conditional(data):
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

def mixture(data):
    from fractions import Fraction
    from collections import Counter
    if type(data)!=dict or set(data)!={'rows','states'}:raise ValueError()
    rows,states=data['rows'],data['states']
    if type(states)!=list or not 1<=len(states)<=64:raise ValueError()
    hist=Counter()
    for item in states:
        if type(item)!=list or len(item)!=2:raise ValueError()
        w,p=item
        if type(w)!=int or not 1<=w<=100 or type(p)!=dict or len(p)>8:raise ValueError()
        for k,q in conditional(dict(rows=rows,present=p))['distribution']:
            hist[k]+=Fraction(w,100)*Fraction(q)
    if sum(hist.values())!=1:raise ValueError()
    return dict(distribution=[[k,str(q)] for k,q in sorted(hist.items())],mean=str(sum(k*q for k,q in hist.items())))

def reserve(data):
    from fractions import Fraction
    if type(data)!=dict or set(data)!={'rows','states','target','confidence'}:raise ValueError()
    target,confidence=data['target'],data['confidence']
    if type(target)!=int or type(confidence)!=int or not 1<=confidence<=100:raise ValueError()
    dist=mixture(dict(rows=data['rows'],states=data['states']))['distribution']
    if not 0<=target<=len({x[0] for x in data['rows']}):raise ValueError()
    hist=[(k,Fraction(q)) for k,q in dist]
    def chance(extra):
        return sum((q for k,q in hist if k+extra>=target),Fraction())
    reserve=next(i for i in range(target+1) if chance(i)*100>=confidence)
    return dict(reserve=reserve,before=str(chance(0)),after=str(chance(reserve)))

def histogram(data):
    from itertools import combinations
    if type(data)!=dict or 'lost' not in data:raise ValueError()
    size=data['lost']
    if type(size)!=int or not 0<=size<=8:raise ValueError()
    base={k:v for k,v in data.items() if k!='lost'}
    normal=reserve(base)['reserve']
    ids=sorted(base['states'][0][1])
    if size>len(ids):raise ValueError()
    from collections import Counter
    from fractions import Fraction
    counts=Counter()
    for group in combinations(ids,size):
        states=[[w,{r:0 if r in group else p[r] for r in ids}] for w,p in base['states']]
        counts[reserve(dict(base,states=states))['reserve']]+=1
    return dict(normal=normal,counts=[[k,v] for k,v in sorted(counts.items())],
                mean=str(Fraction(sum(k*v for k,v in counts.items()),sum(counts.values()))))

def single(data):
    if type(data)!=dict or 'percent' not in data:raise ValueError()
    p=data['percent']
    if type(p)!=int or not 1<=p<=100:raise ValueError()
    bins=histogram({k:v for k,v in data.items() if k!='percent'})['counts']
    total=sum(n for _,n in bins)
    covered=0
    for count,n in bins:
        covered+=n
        if 100*covered>=p*total:
            return dict(backups=count,covered=covered,groups=total)
FIELD, METRIC, START, INCREASING = 'percent', 'backups', 1, True

def solve(rows):
    if type(rows)!=list or not 1<=len(rows)<=16:
        raise ValueError
    events={}
    for row in rows:
        if type(row)!=list or len(row)!=3:
            raise ValueError
        low,cap,data=row
        if type(low)!=int or type(cap)!=int or cap<0:
            raise ValueError
        single(data)
        high=data[FIELD]
        if not START<=low<=high:
            raise ValueError
        def accepts(v):
            score=single(dict(data,**{FIELD:v}))[METRIC]
            return score is not None and score<=cap
        if not accepts(low if INCREASING else high):
            continue
        a,b=low,high
        while a<b:
            mid=(a+b+int(INCREASING))//2
            if INCREASING:
                if accepts(mid):a=mid
                else:b=mid-1
            else:
                if accepts(mid):b=mid
                else:a=mid+1
        left,right=(low,a) if INCREASING else (a,high)
        events[left]=events.get(left,0)+1
        events[right+1]=events.get(right+1,0)-1
    current=best=0
    ranges=[]
    points=sorted(events)
    for x,y in zip(points,points[1:]):
        current+=events[x]
        if current>best:
            best=current
            ranges=[]
        if current==best and best:
            if ranges and ranges[-1][1]==x-1:ranges[-1][1]=y-1
            else:ranges.append([x,y-1])
    return dict(count=best,ranges=ranges)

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
