import hashlib,sys,pathlib,tempfile,subprocess,json
from unitreview import parse,check
S=pathlib.Path(__file__).resolve().with_name('unitreview.py')
source=pathlib.Path(sys.argv[1]).read_bytes()
pin=pathlib.Path(sys.argv[2]).read_text().strip()
assert hashlib.sha256(source).hexdigest()==pin
text=source.decode()
try:
 orig=parse(text)
except ValueError:
 orig=None
 assert text.count('{{SERVICE_WATCHDOG}}')==1
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp);before=d/'b';after=d/'a';before.write_bytes(source)
 # Replacing only the four documented declarations is a fictional local review revision.
 final=[]
 service=False
 for line in text.splitlines():
  t=line.strip()
  if t=='{{SERVICE_WATCHDOG}}':continue
  if t.startswith('['):service=t=='[Service]'
  if service and t.split('=',1)[0] in ('NoNewPrivileges','PrivateTmp','ProtectSystem','ProtectHome'):continue
  final.append(line)
 index=final.index('[Service]')+1
 final[index:index]=['NoNewPrivileges=yes','PrivateTmp=yes','ProtectSystem=strict','ProtectHome=read-only']
 after.write_text('\n'.join(final)+'\n')
 def run(label,p,expected):
  o=d/label
  z=subprocess.run([sys.executable,str(S),'--before',str(before),'--after',str(p),'--receipt',str(o),'--before-sha',pin,'--after-sha',hashlib.sha256(p.read_bytes()).hexdigest()],capture_output=True)
  assert z.returncode==expected,(z.returncode,z.stderr)
  return json.loads(o.read_bytes()) if o.exists() else None
 predicted=2 if orig is None else int(any(x['state']!='matches' for x in check(orig).values()))
 run('original',before,predicted)
 prior=after.read_text().replace('NoNewPrivileges=yes','NoNewPrivileges=no',1).encode()
 before.write_bytes(prior);pin=hashlib.sha256(prior).hexdigest()
 good=run('corrected',after,0);assert good['observed_corrections']==['NoNewPrivileges'] and all(x['state']=='matches' for x in good['after'].values())
 print('Two acceptance checks: stock template held if unrendered, fictional explicit projection of four controls passes.')
