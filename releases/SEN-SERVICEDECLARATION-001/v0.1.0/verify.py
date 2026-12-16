import hashlib,tempfile,pathlib,json,subprocess,sys
p=pathlib.Path(__file__).resolve().with_name('unitreview.py')
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t); bb=d/'before';aa=d/'after'
 weak=b'[Unit]\nDescription=Inert fixture\n[Service]\nNoNewPrivileges=no\nPrivateTmp=yes\nProtectSystem=full\n'
 strong=weak.replace(b'=no',b'=yes').replace(b'=full',b'=strict')+b'ProtectHome=read-only\n'
 def call(name,after,rc):
  bb.write_bytes(weak);aa.write_bytes(after);o=d/name
  r=subprocess.run([sys.executable,str(p),'--before',str(bb),'--after',str(aa),'--receipt',str(o),'--before-sha',hashlib.sha256(weak).hexdigest(),'--after-sha',hashlib.sha256(after).hexdigest()],capture_output=True);assert r.returncode==rc,r.stderr
  return json.loads(o.read_bytes()) if o.exists() else None
 r=call('partial',weak,1);assert r['after']['ProtectHome']['state']=='not_declared';assert r['after']['NoNewPrivileges']['state']=='different_or_unresolved'
 r=call('corrected',strong,0);assert r['observed_corrections']==['NoNewPrivileges','ProtectHome','ProtectSystem']
 assert call('macro',strong.replace(b'read-only',b'%i'),1)['after']['ProtectHome']['state']=='different_or_unresolved'
 assert call('repeat',strong+b'ProtectHome=no\n',2) is None
 assert call('continuation',strong+b'ExecStart=\\\n',2) is None
 assert call('corrected',strong,2)==r
 print('Six CLI outcomes: missing vs differing, three exact declarative corrections, unresolved token, duplicate/continued directive and existing receipt.')
