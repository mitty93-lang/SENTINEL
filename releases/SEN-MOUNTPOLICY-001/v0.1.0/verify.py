import hashlib,json,pathlib,subprocess,sys,tempfile
S=pathlib.Path(__file__).resolve().with_name('mountreview.py')
with tempfile.TemporaryDirectory() as t:
 p=pathlib.Path(t); snapshot=p/'snapshot';policy=p/'policy'
 policy.write_text(json.dumps({'opaque':{'point':'/review','require':['ro','nodev']}}))
 def call(label,b,ex):
  snapshot.write_bytes(b);o=p/label
  cmd=[sys.executable,str(S)]
  for n,f in [('policy',policy),('snapshot',snapshot)]:cmd+=['--'+n,str(f),'--'+n+'-sha',hashlib.sha256(f.read_bytes()).hexdigest()]
  r=subprocess.run(cmd+['--receipt',str(o)],capture_output=True);assert r.returncode==ex,r.stderr
  return json.loads(o.read_bytes())['review']['opaque'] if o.exists() else None
 a=b'12 7 0:2 / /review rw,nodev - tmpfs tmpfs ro\n'
 assert call('matches',a,0)['state']=='matches'
 assert call('diff',a.replace(b'rw,nodev',b'rw'),1)['required_flags_not_observed']==['nodev']
 assert call('missing',a.replace(b'/review',b'/other'),1)['state']=='missing'
 assert call('ambiguous',a+a.replace(b'12 7',b'13 7'),1)['state']=='ambiguous'
 assert call('broken',a.replace(b'ro\n',b'noexec\n'),2) is None
 assert call('matches',a,2)['state']=='matches'
 print('Six CLI outcomes passed, including superblock readonly plus per-mount restrictions.')
