import argparse,hashlib,json,sys,re
from pathlib import Path
def need(v):
 if not v:raise ValueError()
def read(p,pin):
 def unique(x):
  d={}
  for k,v in x:need(k not in d);d[k]=v
  return d
 with p.open('rb') as f:b=f.read(2000001)
 need(len(b)<=2000000 and hashlib.sha256(b).hexdigest()==pin)
 return json.loads(b,object_pairs_hook=unique)
def name(x):
 need(type(x) is str and re.fullmatch('[a-z0-9][a-z0-9-]{0,62}',x));return x
def check(doc):
 k=doc['kind'];version=doc['apiVersion'];i=name(doc['metadata']['name'])
 need((k,version) in [('Pod','v1'),('Deployment','apps/v1'),('StatefulSet','apps/v1'),('DaemonSet','apps/v1'),('Job','batch/v1')])
 s=doc['spec'] if k=='Pod' else doc['spec']['template']['spec']
 need(s.get('os',{}).get('name','linux')=='linux')
 base=s.get('securityContext',{}); need(isinstance(base,dict))
 errs=set()
 for q in ('hostNetwork','hostPID','hostIPC'):
  val=s.get(q,False);need(type(val) is bool)
  if val:errs.add(('pod',q))
 if any('hostPath' in v for v in s.get('volumes',[])):errs.add(('pod','host_path'))
 containers=s['containers']+s.get('initContainers',[])+s.get('ephemeralContainers',[]);need(1<=len(containers)<=128)
 seen=set()
 for c in containers:
  j=name(c['name']);need(j not in seen);seen.add(j)
  x=c.get('securityContext',{});need(type(x) is dict)
  issue=[]
  if x.get('privileged',False) is not False:issue.append('privileged')
  if x.get('allowPrivilegeEscalation') is not False:issue.append('escalation_not_disabled')
  if x.get('runAsNonRoot',base.get('runAsNonRoot')) is not True:issue.append('nonroot_not_declared')
  uid=x.get('runAsUser',base.get('runAsUser'))
  if uid is not None and (type(uid) is not int or uid<=0):issue.append('nonroot_uid')
  sec=x.get('seccompProfile',base.get('seccompProfile',{}))
  if sec.get('type')!='RuntimeDefault':issue.append('runtime_default_seccomp_not_declared')
  cap=x.get('capabilities',{})
  if 'ALL' not in cap.get('drop',[]) or cap.get('add',[]):issue.append('capabilities_not_dropped')
  errs.update((j,t) for t in issue)
 return (k,i),seen,errs
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Offline Linux Pod policy recheck | Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC')
 for k in ('before','after'):
  p.add_argument('--'+k,type=Path,required=True);p.add_argument('--'+k+'-sha',required=True)
 p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 try:
  x,s,b=check(read(a.before,a.before_sha));y,t,c=check(read(a.after,a.after_sha));need(x==y)
  missing=sorted(s-t);added=sorted(t-s);r=dict(decision='hold' if c or missing or added else 'ready',before=sorted(b),after=sorted(c),closed=sorted(b-c) if not missing else [],missing_containers=missing,added_containers=added)
  with a.receipt.open('x') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  sys.exit(int(r['decision']=='hold'))
 except (ValueError,TypeError,OSError,KeyError,AttributeError,RecursionError):sys.exit(2)
