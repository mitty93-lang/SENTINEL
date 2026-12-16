import hashlib,json,pathlib,sys,tempfile,subprocess,xml.etree.ElementTree as E
P=pathlib.Path(__file__).resolve().parent
base=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(base).hexdigest()=='4b2019952d84c7af0e7dc390d9cf34fe0e82f6477966abfc49457f6fb36a2205'
ns='{http://schemas.android.com/apk/res/android}'
def variant(kind):
 root=E.fromstring(base);a=root.find('application')
 if kind=='broad':E.SubElement(a.find('activity/intent-filter'),'data',{ns+'scheme':'example'})
 if kind=='missing':a.find('activity').attrib.pop(ns+'exported')
 if kind in ('true','false'):E.SubElement(a,'receiver',{ns+'name':'.LocalReceiver',ns+'exported':kind})
 return E.tostring(root)
p=dict(approved_launchers={'com.example.android.architecture.blueprints.todoapp.TodoActivity':'activity'})
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def run(n,b,c):
  cmd=[sys.executable,str(P/'surface.py')]
  for k,x in [('policy',json.dumps(p).encode()),('before',b),('after',c)]:
   f=d/k;f.write_bytes(x);cmd+=['--'+k,str(f),'--'+k+'-sha',hashlib.sha256(x).hexdigest()]
  o=d/(n+'.json');r=subprocess.run(cmd+['--receipt',str(o)],capture_output=True)
  return r.returncode,json.loads(o.read_bytes()) if o.exists() else None
 assert run('genuine',base,base)[0]==0
 r,o=run('export',base,variant('true'));assert r==1 and ['.LocalReceiver','unapproved_export_declaration'] in o['after']
 r,o=run('fixed',variant('true'),variant('false'));assert r==0 and len(o['closed'])==1
 r,o=run('broad',base,variant('broad'));assert r==1 and any(v=='launcher_scope_differs' for k,v in o['after'])
 assert run('missing',base,variant('missing'))[0]==1
 assert run('dtd',base,b'<!DOCTYPE manifest [<!ENTITY x "inert">]><manifest/>')==(2,None)
 assert run('fixed',base,base)[0]==2
 print('Seven CLI outcomes: official manifest pass, unexpected export hold, closed declarations, broader launcher hold, missing flag hold, DTD and overwrite rejection.')
