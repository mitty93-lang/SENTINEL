import argparse,hashlib,json,re,stat,sys,zipfile
from email.parser import BytesParser
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from packaging.version import Version
def need(ok):
 if not ok:raise ValueError()
def sha(p,cap):
 need(p.is_file() and not p.is_symlink())
 h=hashlib.sha256();total=0
 with p.open('rb') as f:
  for b in iter(lambda:f.read(65536),b''):
   total+=len(b);need(total<=cap);h.update(b)
 return h.hexdigest()
def inspect(a):
 need(sha(a.policy,1000000)==a.pin)
 p=json.loads(a.policy.read_bytes());env=p['marker_environment']
 need(set(env)==set('implementation_name implementation_version os_name platform_machine platform_release platform_system platform_version python_full_version platform_python_implementation python_version sys_platform'.split()))
 need(all(type(v) is str and len(v)<=80 for v in env.values()))
 need(type(p['wheelset']) is list and 1<=len(p['wheelset'])<=100);nodes={};missing=[]
 for n in p['wheelset']:
  name=canonicalize_name(n['name'],validate=True);need(name not in nodes)
  f=n['filename'];need(re.fullmatch('[A-Za-z0-9_.-]+\\.whl',f))
  path=a.wheels/f
  if not path.exists():missing.append(name);nodes[name]=None;continue
  need(sha(path,32*1024*1024)==n['sha256'])
  with zipfile.ZipFile(path) as z:
   members=[i for i in z.infolist() if re.fullmatch(r'[A-Za-z0-9_.-]+\.dist-info/METADATA',i.filename)]
   need(len(members)==1 and members[0].file_size<=262144 and not stat.S_ISLNK(members[0].external_attr>>16))
   m=BytesParser().parsebytes(z.read(members[0]));need(len(m.get_all('Name',[]))==len(m.get_all('Version',[]))==1)
   need(canonicalize_name(m['Name'],validate=True)==name and Version(m['Version'])==Version(n['version']))
   reqs=[Requirement(r) for r in m.get_all('Requires-Dist',[])]
   need(all(req.url is None for req in reqs))
   nodes[name]=(Version(m['Version']),reqs,{canonicalize_name(v) for v in m.get_all('Provides-Extra',[])})
 need(len(nodes)<=100)
 stack=[(canonicalize_name(p['root'],validate=True),canonicalize_name(e) if e else '') for e in ['']+p['extras']]
 visited=set();issues=set();edges=set()
 while stack:
  name,extra=stack.pop()
  if (name,extra) in visited:continue
  visited.add((name,extra))
  row=nodes.get(name)
  if row is None:issues.add((name,'missing_wheel'));continue
  ver,reqs,extras=row
  if extra and extra not in extras:issues.add((name,'unknown_extra:'+extra));continue
  for req in reqs:
   if req.marker and not req.marker.evaluate({**env,'extra':extra}):continue
   child=canonicalize_name(req.name)
   edges.add((name,child,str(req.specifier),extra))
   r=nodes.get(child)
   if r is None:issues.add((child,'missing_wheel'));continue
   if not req.specifier.contains(r[0],prereleases=True):issues.add((child,'version_outside_constraint'));continue
   stack.append((child,''))
   stack.extend((child,canonicalize_name(e)) for e in req.extras)
 orphans=set(nodes)-{name for name,_ in visited}
 return {'decision':'hold' if issues or missing else 'ready','issues':sorted(issues),'missing_pinned':sorted(missing),'edges':sorted(edges),'unused_pinned':sorted(orphans),'policy_sha256':a.pin}
if __name__=='__main__':
 p=argparse.ArgumentParser(description='Offline declared wheel dependency closure | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC')
 p.add_argument('policy',type=Path);p.add_argument('pin');p.add_argument('wheels',type=Path);p.add_argument('receipt',type=Path)
 a=p.parse_args()
 try:
  r=inspect(a)
  with a.receipt.open('x') as f:json.dump(r,f,sort_keys=True);f.write('\n')
  sys.exit(int(r['decision']=='hold'))
 except (ValueError,TypeError,KeyError,OSError,RecursionError,AttributeError,zipfile.BadZipFile):sys.exit(2)
