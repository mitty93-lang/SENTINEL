import sqlite3,tempfile,pathlib,hashlib,subprocess,json,sys,shutil
S=pathlib.Path(__file__).resolve().with_name('journal.py')
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp);live=d/'owned';live.mkdir();db=live/'snapshot.db';saved=d/'saved';saved.mkdir()
 con=sqlite3.connect(db);assert con.execute('PRAGMA journal_mode=WAL').fetchone()[0]=='wal'
 con.execute('create table sample(i integer)');con.execute('insert into sample values (2)');con.commit()
 def capture():
  for f in saved.iterdir():f.unlink()
  for f in live.iterdir():shutil.copyfile(f,saved/f.name)
 capture();assert (saved/'snapshot.db-wal').stat().st_size>0
 def cli(label,code,receipt=None):
  o=d/label; args=[sys.executable,str(S),str(saved),str(o)]
  if receipt is not None:
   f=d/'checkpoint';bb=json.dumps(receipt).encode();f.write_bytes(bb);args+=['--checkpoint',str(f),'--checkpoint-sha',hashlib.sha256(bb).hexdigest()]
  r=subprocess.run(args,capture_output=True);assert r.returncode==code,(r.returncode,r.stderr)
  return json.loads(o.read_bytes()) if o.exists() else None
 a=cli('wal',1);assert 'sidecar_present' in a['reasons']
 (saved/'snapshot.db-wal').unlink();(saved/'snapshot.db-shm').unlink()
 assert cli('without-proof',1)['reasons']==['checkpoint_evidence_absent']
 assert con.execute('PRAGMA wal_checkpoint(TRUNCATE)').fetchone()==(0,0,0)
 assert con.execute('SELECT i FROM sample').fetchone()==(2,);con.close()
 capture();assert not (saved/'snapshot.db-wal').exists()
 g=dict(main_sha256=hashlib.sha256(db.read_bytes()).hexdigest(),size=db.stat().st_size,checkpoint_outcome='closed_and_checkpointed')
 assert 'stale_or_unrelated_checkpoint' in cli('stale-receipt',1,dict(g,main_sha256='0'*64))['reasons']
 assert cli('ready',0,g)['sidecars']==[]
 assert cli('ready',2,g)['status']=='handoff_review_ready'
 (saved/'unexpected').touch();assert cli('foreign',2,g) is None
 print('Six real SQLite fixture paths: active WAL copied, absent sidecar without proof held, native checkpoint and row verified, exact handoff accepted, wrong receipt/extra/output reuse rejected.')
