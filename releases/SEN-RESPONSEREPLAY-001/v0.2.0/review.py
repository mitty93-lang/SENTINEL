import argparse,hashlib,json,re,sys
from pathlib import Path
def need(b):
 if not b:raise ValueError()
def read(file,pin):
 def pairs(x):
  r={}
  for k,v in x:need(k not in r);r[k]=v
  return r
 def reject(x):raise ValueError()
 if not file.is_file() or file.is_symlink():raise ValueError()
 with file.open('rb') as f:b=f.read(2000001)
 need(len(b)<=2000000 and hashlib.sha256(b).hexdigest()==pin)
 return json.loads(b,object_pairs_hook=pairs,parse_constant=reject)
def schema_check(s,d=0):
 need(d<=30 and type(s) is dict)
 t=s.get('type')
 allowed={'object':{'required','properties','additionalProperties'},'array':{'items','minItems'},'string':{'enum','minLength'},'integer':set(),'boolean':set(),'null':set()}
 need(t in allowed and set(s)<=allowed[t]|{'type'})
 if t=='object':
  props=s.get('properties',{});req=s.get('required',[])
  need(type(props) is dict and all(re.fullmatch(r'[A-Za-z0-9_-]{1,80}',k) for k in props))
  need(type(req) is list and all(type(k) is str for k in req) and len(req)==len(set(req)) and set(req)<=set(props))
  need(type(s.get('additionalProperties',True)) is bool)
  for child in props.values():schema_check(child,d+1)
 elif t=='array':
  need('items' in s and type(s.get('minItems',0)) is int and s.get('minItems',0)>=0)
  schema_check(s['items'],d+1)
 elif t=='string':
  need(type(s.get('minLength',0)) is int and s.get('minLength',0)>=0)
  if 'enum' in s:need(type(s['enum']) is list and len(s['enum'])>0 and all(type(v) is str for v in s['enum']))
def audit(schema,x):
 errors=[];seen=0
 def find(s,x,p,d):
  nonlocal seen
  seen+=1;need(seen<=100000 and d<=30 and type(s) is dict)
  t=s.get('type')
  types={'object':dict,'array':list,'string':str,'integer':int,'boolean':bool,'null':type(None)}
  need(t in types and set(s)<=({'type','required','properties','additionalProperties'} if t=='object' else {'type','items','minItems'} if t=='array' else {'type','enum','minLength'} if t=='string' else {'type'}))
  if type(x) is not types[t]:errors.append((p,'wrong_type'));return
  if t=='object':
   props=s.get('properties',{}); req=s.get('required',[])
   need(type(props) is dict and all(re.fullmatch('[A-Za-z0-9_-]{1,80}',k) for k in props) and type(req) is list and set(req)<=set(props) and type(s.get('additionalProperties',True)) is bool)
   for k in req:
    if k not in x:errors.append((p+'/'+k,'required_missing'))
   if not s.get('additionalProperties',True) and x.keys()-props.keys():errors.append((p,'additional_property'))
   for k in props:
    if k in x:find(props[k],x[k],p+'/'+k,d+1)
  elif t=='array':
   n=s.get('minItems',0);need(type(n) is int and n>=0 and 'items' in s)
   if len(x)<n:errors.append((p,'too_few_items'))
   for i,v in enumerate(x):find(s['items'],v,p+'/'+str(i),d+1)
  elif t=='string':
   q=s.get('minLength',0);need(type(q) is int and q>=0)
   if len(x)<q:errors.append((p,'too_short'))
   if 'enum' in s:
    need(type(s['enum']) is list and all(type(v) is str for v in s['enum']))
    if x not in s['enum']:errors.append((p,'not_allowed'))
 find(schema,x,'',0)
 return errors
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Offline saved JSON response regression | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC')
 for k in ('contract','baseline','candidate'):
  p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha',required=True)
 p.add_argument('--route',default='/sample-config');p.add_argument('--method',default='get',choices=('get','post','put','delete','patch','options','head','trace'));p.add_argument('--status',default='200');p.add_argument('--media',default='application/json');p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 try:
  api,b,c=[read(getattr(a,k),getattr(a,k+'_sha')) for k in ('contract','baseline','candidate')]
  need(api['openapi']=='3.1.0')
  need(re.fullmatch(r'[1-5][0-9]{2}',a.status) and a.media in ('application/json','application/problem+json'))
  s=api['paths'][a.route][a.method]['responses'][a.status]['content'][a.media]['schema']
  schema_check(s)
  old,new=audit(s,b),audit(s,c)
  if old:result='invalid_baseline_contract'
  else:result='hold' if new else 'ready'
  with a.receipt.open('x') as f:json.dump(dict(decision=result,baseline=old,candidate=new,selector=dict(method=a.method,status=a.status,media=a.media),inputs={k:getattr(a,k+'_sha') for k in ('contract','baseline','candidate')}),f,sort_keys=True)
  sys.exit(int(result!='ready'))
 except (ValueError,TypeError,KeyError,OSError,AttributeError,RecursionError):sys.exit(2)
