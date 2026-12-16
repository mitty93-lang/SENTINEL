import pathlib,tempfile,hashlib,subprocess,json,sys,os
S=pathlib.Path(__file__).resolve().with_name('gate.py')
with tempfile.TemporaryDirectory() as tmp:
 root=pathlib.Path(tmp);p=root/'policy';d=root/'stage';d.mkdir();f=d/'sample'; original=b'owned harmless sample\n'
 p.write_text(json.dumps(dict(sample={'sha256':hashlib.sha256(original).hexdigest(),'mode':'0644'})))
 def call(n,ex):
  o=root/n;r=subprocess.run([sys.executable,str(S),'--policy',str(p),'--policy-sha',hashlib.sha256(p.read_bytes()).hexdigest(),'--stage',str(d),'--receipt',str(o)],capture_output=True)
  assert r.returncode==ex,r.stderr
  return json.loads(o.read_bytes()) if o.exists() else None
 f.write_bytes(original);f.chmod(0o644);assert call('clean',0)['findings']['sample']==[]
 f.chmod(0o600);assert call('mode',1)['findings']['sample']==['mode_differs'];f.chmod(0o644)
 f.write_bytes(b'changed');assert call('digest',1)['findings']['sample']==['content_digest_differs'];f.write_bytes(original)
 side=root/'other';os.link(f,side);assert call('linked',1)['findings']['sample']==['linked'];side.unlink()
 f.unlink();assert call('missing',1)['findings']['sample']==['missing']
 side.write_bytes(original);f.symlink_to(side);assert call('symlink',1)['findings']['sample']==['nonregular'];f.unlink()
 f.write_bytes(original);f.chmod(0o644);(d/'unbooked').touch();assert call('extra',1)['unexpected_count']==1;(d/'unbooked').unlink()
 assert call('restored',0)['findings']['sample']==[]
 assert call('clean',2)['findings']['sample']==[]
 print('Nine Linux CLI paths with real file modes, bytes, hard links, symbolic links, paths, restoration and no overwrite.')
