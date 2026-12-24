"""Standalone fictional classroom language worksheet edition studio."""
import argparse,contextlib,hashlib,html,io,json,os,re,stat,sys,tempfile,zipfile
from pathlib import Path
SCHEMA='sentinel.classroom-editions.v1';ID=re.compile(r'classroom-[a-z0-9-]{1,24}\Z')
LIMIT=2*1024*1024
# Fixed original classroom content only. No user text, real data, execution, or general document import.
EXERCISES={
 'capitalization':('Rewrite the sentence using the correct initial capital.','the imaginary library is open.','The imaginary library is open.'),
 'punctuation':('Add the missing final punctuation.','Where is the paper moon','Where is the paper moon?'),
 'spacing':('Correct the extra space.','A  blue kite floats.','A blue kite floats.'),
 'ordering':('Arrange these words into a sentence.','sings / robin / The','The robin sings.'),
 'plural':('Choose the plural of the noun.','one cloud → two ___','clouds'),
 'spelling':('Correct the misspelled word.','The toy rabit hops.','The toy rabbit hops.'),
 'quotation':('Add quotation marks around the spoken words.','The puppet says Hello.','The puppet says “Hello.”'),
 'agreement':('Choose the correct verb.','The paper boats (float/floats).','The paper boats float.'),
}
def fail(msg):raise ValueError(msg)
def unique(pairs):
 d={}
 for k,v in pairs:
  if k in d:fail('duplicate JSON key')
  d[k]=v
 return d
def parse(raw):
 return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=lambda _:fail('nonfinite value'))
def encode(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def digest(raw):return hashlib.sha256(raw).hexdigest()
def read(p,cap=LIMIT):
 p=Path(p)
 if p.is_symlink() or not p.is_file():fail('regular local file required')
 with p.open('rb') as f:b=f.read(cap+1)
 if len(b)>cap:fail('file exceeds limit')
 return b
def exact(x,keys):return type(x)is dict and set(x)==set(keys)
def check_id(x):
 if type(x)is not str or not ID.fullmatch(x):fail('use a fictional classroom- identifier')
 return x
def edition(d):
 if not exact(d,('worksheets','layout')) or type(d['worksheets'])is not list or not 1<=len(d['worksheets'])<=len(EXERCISES) or any(type(k)is not str or k not in EXERCISES for k in d['worksheets']) or len(set(d['worksheets']))!=len(d['worksheets']) or d['layout'] not in ('compact','spacious'):fail('invalid worksheet selection or layout')
 return d
def pack_state(state):return {'schema':SCHEMA,'state':state,'sha256':digest(encode(state))}
def validate(state):
 if not exact(state,('projects',)) or type(state['projects'])is not dict or len(state['projects'])>32:fail('invalid workspace projects')
 for key,values in state['projects'].items():
  check_id(key)
  if type(values)is not list or not 1<=len(values)<=50:fail('invalid edition inventory')
  last=None
  for i,row in enumerate(values,1):
   if not exact(row,('revision','previous','edition','sha256')) or type(row['revision'])is not int or row['revision']!=i or row['previous']!=last:fail('invalid ordered edition chain')
   edition(row['edition'])
   if row['sha256']!=digest(encode({k:v for k,v in row.items() if k!='sha256'})):fail('edition digest mismatch')
   last=row['sha256']
 return state
def load(p):
 raw=read(p);d=parse(raw)
 if not exact(d,('schema','state','sha256')) or d['schema']!=SCHEMA or d['sha256']!=digest(encode(d['state'])) or raw!=encode(d):fail('workspace inventory seal invalid')
 return validate(d['state'])
def checked_out(p):
 p=Path(p)
 if p.parent.is_symlink() or not p.parent.is_dir() or p.exists() or p.is_symlink():fail('fresh output path required')
 return p
def exclusive(p,b):
 p=checked_out(p);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
 except BaseException:
  with contextlib.suppress(OSError):p.unlink()
  raise
def initialize(p):exclusive(p,encode(pack_state({'projects':{}})))
@contextlib.contextmanager
def lock(p):
 p=Path(p);l=p.with_name(p.name+'.lock')
 fd=os.open(l,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 try:
  os.close(fd);yield
 finally:
  with contextlib.suppress(OSError):l.unlink()
def atomic(p,state):
 p=Path(p);b=encode(pack_state(validate(state)))
 if len(b)>LIMIT:fail('workspace limit')
 fd,temp=tempfile.mkstemp(prefix='.classroom-editions-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  if p.is_symlink() or not p.is_file():fail('workspace no longer regular')
  os.replace(temp,p)
 finally:
  with contextlib.suppress(OSError):os.unlink(temp)
def add(p,key,data,expected):
 check_id(key);edition(data)
 if type(expected)is not int or expected<0:fail('invalid expected revision')
 with lock(p):
  state=load(p);projects=state['projects'];rows=projects.get(key,[])
  if len(rows)!=expected:fail('stale expected revision')
  if len(rows)>=50 or key not in projects and len(projects)>=32:fail('workspace capacity')
  if rows and rows[-1]['edition']==data:fail('identical edition; no revision added')
  rec={'revision':len(rows)+1,'previous':rows[-1]['sha256'] if rows else None,'edition':data}
  rec['sha256']=digest(encode(rec));projects[key]=[*rows,rec];atomic(p,state);return rec
def get(state,key,revision=None):
 check_id(key);rows=state['projects'].get(key)
 if not rows:fail('unknown classroom')
 if revision is None:return rows[-1]
 if type(revision)is not int or not 1<=revision<=len(rows):fail('unknown revision')
 return rows[revision-1]
def render(key,row,role):
 if role not in ('learner','teacher'):fail('invalid packet role')
 title=f'{key} · edition {row["revision"]} · {role} packet'
 space='3em' if row['edition']['layout']=='spacious' else '1em'
 parts=['<!doctype html><html lang="en"><meta charset="utf-8"><title>'+html.escape(title)+'</title><style>body{font:18px system-ui;max-width:44rem;margin:2rem auto;padding:1rem}li{margin-bottom:'+space+'}h1{font-size:1.4em}@media print{body{margin:0}li{break-inside:avoid}}</style><main><h1>'+html.escape(title)+'</h1><ol>']
 for n in row['edition']['worksheets']:
  prompt,text,answer=EXERCISES[n]
  parts.append('<li><strong>'+html.escape(prompt)+'</strong><p>'+html.escape(text)+'</p>')
  if role=='teacher':parts.append('<p><strong>Answer:</strong> '+html.escape(answer)+'</p>')
  else:parts.append('<p>Response: __________________________________</p>')
  parts.append('</li>')
 parts.append('</ol><footer>Adam Joseph Rivers, CEO &amp; Founder, Synthicsoft Labs LLC</footer></main></html>')
 return ''.join(parts).encode()
def contents(key,row,role):
 data=render(key,row,role)
 meta={'schema':'sentinel.classroom-packet.v1','classroom':key,'revision':row['revision'],'edition_sha256':row['sha256'],'role':role,'worksheets':row['edition']['worksheets'],'layout':row['edition']['layout'],'html_sha256':digest(data)}
 payload={'packet.html':data,'receipt.json':encode(meta)}
 payload['SHA256SUMS']=(''.join(digest(v)+'  '+k+'\n' for k,v in sorted(payload.items()))).encode()
 return payload
def zip_bytes(files):
 f=io.BytesIO()
 with zipfile.ZipFile(f,'w') as z:
  for name,data in sorted(files.items()):
   i=zipfile.ZipInfo(name,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,data,compresslevel=9)
 return f.getvalue()
def export_packet(p,key,revision,role,out):
 r=get(load(p),key,revision);data=zip_bytes(contents(key,r,role));exclusive(out,data);return {'sha256':digest(data),'bytes':len(data),'revision':r['revision'],'role':role}
def verify_packet(p,key,revision,role,archive):
 r=get(load(p),key,revision);actual=read(archive,256*1024);expected=zip_bytes(contents(key,r,role))
 if actual!=expected:fail('packet does not match pinned edition and role')
 return {'verified':True,'sha256':digest(actual),'revision':r['revision'],'role':role}
def restore_packet(p,key,revision,role,archive,out):
 verify_packet(p,key,revision,role,archive)
 r=get(load(p),key,revision);files=contents(key,r,role);out=checked_out(out)
 out.mkdir(mode=0o700)
 try:
  for n,b in files.items():exclusive(out/n,b)
 except BaseException:
  for n in files:
   with contextlib.suppress(OSError):(out/n).unlink()
  with contextlib.suppress(OSError):out.rmdir()
  raise
 return {'restored':True,'files':sorted(files)}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workspace',required=True);s=p.add_subparsers(dest='cmd',required=True)
 s.add_parser('init');s.add_parser('list');a=s.add_parser('add');a.add_argument('classroom');a.add_argument('--edition',required=True);a.add_argument('--expected',type=int,required=True)
 a=s.add_parser('history');a.add_argument('classroom')
 a=s.add_parser('show');a.add_argument('classroom');a.add_argument('--revision',type=int)
 for cmd in ('export','verify','restore'):
  a=s.add_parser(cmd);a.add_argument('classroom');a.add_argument('--revision',type=int,required=True);a.add_argument('--role',choices=('learner','teacher'),required=True)
  if cmd!='export':a.add_argument('--archive',required=True)
  if cmd!='verify':a.add_argument('--out',required=True)
 x=p.parse_args();w=x.workspace
 try:
  if x.cmd=='init':initialize(w);r={'initialized':True}
  elif x.cmd=='list':r={k:{'head':v[-1]['revision'],'sha256':v[-1]['sha256']} for k,v in sorted(load(w)['projects'].items())}
  elif x.cmd=='add':r=add(w,x.classroom,parse(read(x.edition,8192)),x.expected)
  elif x.cmd=='history':state=load(w);get(state,x.classroom);r=state['projects'][x.classroom]
  elif x.cmd=='show':r=get(load(w),x.classroom,x.revision)
  elif x.cmd=='export':r=export_packet(w,x.classroom,x.revision,x.role,x.out)
  elif x.cmd=='verify':r=verify_packet(w,x.classroom,x.revision,x.role,x.archive)
  else:r=restore_packet(w,x.classroom,x.revision,x.role,x.archive,x.out)
  print(encode(r).decode().rstrip())
 except (ValueError,OSError,UnicodeError,TypeError,RecursionError) as e:p.exit(2,'Classroom edition held: '+str(e)+'\n')
if __name__=='__main__':main()
