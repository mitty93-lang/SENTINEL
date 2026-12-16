import json,hashlib,tempfile,pathlib,subprocess,sys
P=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as t:
 d=pathlib.Path(t); n=d/'in.ipynb';r=d/'receipt';o=d/'draft.ipynb'
 obj=dict(nbformat=4,nbformat_minor=5,metadata={'widget':'owned illustrative'},cells=[dict(cell_type='code',id='c',metadata={},source='print(1)',execution_count=4,outputs=[dict(output_type='stream',name='stdout',text='example')])])
 raw=json.dumps(obj).encode();n.write_bytes(raw)
 subprocess.run([sys.executable,str(P/'notebook.py'),n,r,'--sha',hashlib.sha256(raw).hexdigest()],check=True)
 def call(r,o,sha,expected):
  x=subprocess.run([sys.executable,str(P/'extract_draft.py'),r,o,'--receipt-sha',sha],capture_output=True);assert x.returncode==expected,x.stderr
 original=r.read_bytes(); pin=hashlib.sha256(original).hexdigest()
 call(r,o,pin,0);v=json.loads(o.read_bytes());assert v['cells'][0]['source']=='print(1)' and v['cells'][0]['outputs']==[] and v['metadata']=={}
 call(r,o,pin,2);assert json.loads(o.read_bytes())==v
 edit=json.loads(original);edit['draft']['cells'][0]['outputs']=[{'owned':'inert'}]
 changed=json.dumps(edit).encode();r.write_bytes(changed)
 call(r,d/'pinblocked',pin,2);call(r,d/'draftblocked',hashlib.sha256(changed).hexdigest(),2)
 assert not (d/'pinblocked').exists() and not (d/'draftblocked').exists()
 print('Four extraction CLI paths, pin and restored cached data rejected even with new pin, no overwrite.')
