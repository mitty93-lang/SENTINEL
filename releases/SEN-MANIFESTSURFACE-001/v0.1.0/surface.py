# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,json,re,sys,xml.etree.ElementTree as E
from pathlib import Path
A='{http://schemas.android.com/apk/res/android}'
KINDS={'activity','activity-alias','service','receiver','provider'}
def need(x):
 if not x:raise ValueError()
def read(p,pin,maxsize):
 if p.is_symlink() or not p.is_file():raise ValueError()
 with p.open('rb') as f:r=f.read(maxsize+1)
 need(len(r)<=maxsize and hashlib.sha256(r).hexdigest()==pin)
 return r
def safe_label(s):
 need(type(s) is str and re.fullmatch(r'\.?[A-Za-z_][A-Za-z0-9_.$]{0,158}',s));return s
def parse(raw):
 data=raw.decode('utf-8');need(not re.search(r'<!\s*(?:DOCTYPE|ENTITY)',data,re.I))
 root=E.fromstring(data);need(root.tag=='manifest')
 apps=root.findall('application');need(len(apps)==1)
 
 app=apps[0]
 app_enabled=app.get(A+'enabled','true')
 package=root.get('package')
 if package is not None:need(re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+',package))
 def resolved(label):
  if package is None:return label
  if label.startswith('.'):return package+label
  return label if '.' in label else package+'.'+label
 seen={}; effective=set()
 for x in apps[0]:
  if x.tag not in KINDS:continue
  n=safe_label(x.get(A+'name'))
  need(n not in seen and resolved(n) not in effective and len(seen)<1000)
  effective.add(resolved(n))
  target=None
  if x.tag=='activity-alias':
   target=safe_label(x.get(A+'targetActivity'))
   before={resolved(k):v for k,v in seen.items()}
   need(resolved(target) in before and before[resolved(target)]['kind']=='activity')
   target=before[resolved(target)]['enabled']
  filt=[]
  for f in x.findall('intent-filter'):
   acts=sorted(safe_label(v.get(A+'name')) for v in f.findall('action'))
   cats=sorted(safe_label(v.get(A+'name')) for v in f.findall('category'))
   filt.append((acts,cats,bool(f.findall('data')),any(v.tag not in ('action','category','data') for v in f)))
  seen[n]=dict(kind=x.tag,exported=x.get(A+'exported'),enabled=x.get(A+'enabled','true'),filters=filt,app_enabled=app_enabled,target_enabled=target)
 return seen
def review(rows,p):
 issues=[]
 for name,v in sorted(rows.items()):
  enabled=v['enabled'];exp=v['exported']
  if enabled not in ('true','false') or exp not in ('true','false'):
   issues.append((name,'explicit_literal_state_required'));continue
  if exp=='false':continue
  if name not in p:
   issues.append((name,'unapproved_export_declaration'));continue
  if v['kind']!=p[name] or v['filters']!=[(['android.intent.action.MAIN'],['android.intent.category.LAUNCHER'],False,False)]:
   issues.append((name,'launcher_scope_differs'))
 for name in p:
  if name not in rows or rows[name]['exported']!='true' or rows[name]['enabled']!='true' or rows[name]['app_enabled']!='true' or rows[name]['target_enabled'] not in (None,'true'):
   issues.append((name,'approved_launcher_not_available'))
 return sorted(issues)
def unique(seq):
 out={}
 for k,v in seq:
  need(k not in out);out[k]=v
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Offline manifest exposure recheck | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC')
 for x in ('policy','before','after'):
  p.add_argument('--'+x,type=Path,required=True);p.add_argument('--'+x+'-sha',required=True)
 p.add_argument('--receipt',type=Path,required=True);a=p.parse_args()
 try:
  policy=json.loads(read(a.policy,a.policy_sha,65536),object_pairs_hook=unique)
  need(set(policy)=={'approved_launchers'} and 1<=len(policy['approved_launchers'])<=100)
  p={safe_label(k):v for k,v in policy['approved_launchers'].items()}
  need(all(v in ('activity','activity-alias') for v in p.values()))
  b=review(parse(read(a.before,a.before_sha,256000)),p);c=review(parse(read(a.after,a.after_sha,256000)),p)
  o=dict(decision='hold' if c else 'ready',before=b,after=c,closed=[i for i in b if i not in c],policy_sha256=a.policy_sha,before_sha256=a.before_sha,after_sha256=a.after_sha)
  with a.receipt.open('x') as f:json.dump(o,f,sort_keys=True);f.write('\n')
  sys.exit(int(bool(c)))
 except (OSError,ValueError,TypeError,KeyError,RecursionError,AttributeError,E.ParseError):sys.exit(2)
