import csv,hashlib,json,pathlib,shutil,subprocess,sys,tempfile
P=pathlib.Path(__file__).resolve().parent
reg=pathlib.Path(sys.argv[1]).resolve();src=pathlib.Path(sys.argv[2]); ids=sorted(p.stem for p in src.glob('*.zip'));assert len(ids)==3
rows={x['id']:x for x in json.loads(reg.read_bytes())['entries'] if x['id'] in ids}
def pin(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as tmp:
 d=pathlib.Path(tmp);a=d/'archives';shutil.copytree(src,a)
 scope=d/'scope';scope.write_text(json.dumps({'owners':{i:'fictional-review-owner' for i in ids}}))
 book=d/'book'
 with book.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('asset_id','owner','version','sha256'))
  w.writerows((i,'fictional-review-owner',rows[i]['version'],rows[i]['package_sha256']) for i in ids)
 def imp(name,code):
  p=d/name;r=subprocess.run([sys.executable,str(P/'receipt_import.py'),'--registry',str(reg),'--registry-sha',pin(reg),'--scope',str(scope),'--scope-sha',pin(scope),'--archives',str(a),'--out',str(p)],capture_output=True)
  assert r.returncode==code,(r.returncode,r.stderr);return p
 def check(name,b,c,code,fmt='json'):
  p=d/name;cmd=[sys.executable,str(P/'roster.py'),'--format',fmt,'--receipt',str(p)]
  for k,f in [('expected',book),('baseline',b),('candidate',c)]:cmd+=['--'+k,str(f),'--'+k+'-sha',pin(f)]
  r=subprocess.run(cmd,capture_output=True);assert r.returncode==code,(r.returncode,r.stderr)
  return json.loads(p.read_bytes())
 clean=imp('clean',0);assert len(json.loads(clean.read_bytes())['entries'])==3
 (a/(ids[0]+'.zip')).unlink()
 with (a/(ids[1]+'.zip')).open('ab') as f:f.write(b'inert test mutation')
 held=imp('held',1);assert sum(x['state']=='hold' for x in check('held-receipt',clean,held,1)['candidate'])==2
 for f in src.glob('*.zip'):shutil.copy2(f,a/f.name)
 restored=imp('restored',0);assert check('restored-receipt',held,restored,0)['verified_closures']==ids[:2]
 (a/'extra.zip').write_bytes(b'none');imp('extra',2);(a/'extra.zip').unlink()
 imp('clean',2)
 zero=d/'zero.csv';zero.write_text('asset_id,owner,version,sha256\n')
 assert sum(x['state']=='hold' for x in check('empty-observation',book,zero,1,'csv')['candidate'])==3
print('Matched three actual published archives; missing and mutated archives held, exact replacements closed both; extra file and output reuse rejected; empty CSV remains a valid zero-observation hold.')
