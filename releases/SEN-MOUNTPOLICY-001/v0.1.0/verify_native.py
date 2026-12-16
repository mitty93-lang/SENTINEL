import hashlib,json,os,pathlib,subprocess,sys,tempfile
from mountreview import read
p=pathlib.Path(__file__).resolve().parent
raw=pathlib.Path('/proc/self/mountinfo').read_bytes()
rows=read(raw.decode());assert sum(map(len,rows.values()))==len(raw.splitlines()) and len(rows['/'])==1
ro=bool(os.statvfs('/').f_flag & os.ST_RDONLY)
m,s=rows['/'][0];assert ro==('ro' in m or 'ro' in s)
with tempfile.TemporaryDirectory() as d:
 x=pathlib.Path(d);a=x/'snapshot';a.write_bytes(raw);b=x/'policy';o=x/'receipt'
 # /proc is guaranteed native in this specific Linux harness; other mountpoint is absent.
 point='/__sentinel_private_nonexistent_mount__';assert point not in rows
 b.write_text(json.dumps({'absent':{'point':point,'require':['ro']},'root':{'point':'/','require':['ro']}}))
 def sha(z):return hashlib.sha256(z.read_bytes()).hexdigest()
 q=subprocess.run([sys.executable,str(p/'mountreview.py'),'--policy',b,'--policy-sha',sha(b),'--snapshot',a,'--snapshot-sha',sha(a),'--receipt',o],capture_output=True)
 assert q.returncode==1,q.stderr
 r=json.loads(o.read_bytes())['review'];assert r['absent']['state']=='missing' and r['root']['state']==('matches' if ro else 'configuration_differs')
 print('Native Linux replay:',len(raw.splitlines()),'records; readonly independently agrees with statvfs, absent scope held.')
