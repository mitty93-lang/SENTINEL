from pathlib import Path
from tempfile import TemporaryDirectory
import copy,hashlib,json,subprocess,sys
script=Path(__file__).resolve().with_name('notebook.py')
clean=dict(nbformat=4,nbformat_minor=5,metadata={'widgets':{'cache':'must-not-pass'}},cells=[dict(cell_type='code',id='c1',metadata={'route':'must-not-pass'},source=['print(1)\n'],execution_count=1,outputs=[dict(output_type='stream',name='stdout',text=['must-not-pass'])]),dict(cell_type='markdown',id='m2',metadata={},source='Independent notes')])
with TemporaryDirectory() as tmp:
 d=Path(tmp);src=d/'owned.ipynb'
 def run(n,obj,rc,bad=False):
  raw=json.dumps(obj).encode();src.write_bytes(raw);out=d/n
  r=subprocess.run([sys.executable,str(script),src,out,'--sha',('0'*64 if bad else hashlib.sha256(raw).hexdigest())],capture_output=True);assert r.returncode==rc,r.stderr
  return out.read_bytes() if out.exists() else None
 x=run('ready',clean,0);r=json.loads(x);assert b'must-not-pass' not in x and r['removed_output_items']==1
 assert r['draft']['cells'][0]['source']==clean['cells'][0]['source'] and r['draft']['cells'][0]['execution_count'] is None
 again=run('again',r['draft'],0);assert json.loads(again)['draft']==r['draft']
 attachment=copy.deepcopy(clean);attachment['cells'][1]['attachments']={'owned.bin':{'text/plain':'inert'}}
 assert json.loads(run('attachment',attachment,1))['draft'] is None
 raw=copy.deepcopy(clean);raw['cells'][1]['cell_type']='raw';assert json.loads(run('raw',raw,1))['blocks'][0]['reason']=='raw_cell_requires_manual_review'
 duplicate=copy.deepcopy(clean);duplicate['cells'][1]['id']='c1';assert run('duplicate',duplicate,2) is None
 assert run('changed',clean,2,True) is None
 assert run('ready',attachment,2)==x
 print('Seven notebook CLI outcomes, exact source preserved, cached data dropped, idempotence, raw/attachment hold, wrong pin and no overwrite.')
