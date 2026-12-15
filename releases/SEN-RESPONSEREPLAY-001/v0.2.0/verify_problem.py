import hashlib,json,pathlib,re,sys,subprocess,tempfile
P=pathlib.Path(__file__).resolve().parent
rfc_bytes=pathlib.Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(rfc_bytes).hexdigest()=='f2b3db92fb0bf3489cb3841a0da0c0d88dff40797b64d40b6123085183886c7b'
rfc=rfc_bytes.decode('utf-8')
m=re.search(r'HTTP/1\.1 403 Forbidden\s+Content-Type: application/problem\+json\s+Content-Language: en\s+(\{.*?\n\s*\})',rfc,re.S)
assert m
base=m[1].encode();v=json.loads(base)
assert v['balance']==30 and len(v['accounts'])==2
props={'type':{'type':'string','minLength':1},'title':{'type':'string','minLength':1},'detail':{'type':'string'},'instance':{'type':'string'},'balance':{'type':'integer'},'accounts':{'type':'array','minItems':1,'items':{'type':'string','minLength':1}}}
def contract(props):
 return json.dumps({'openapi':'3.1.0','paths':{'/archive-example':{'post':{'responses':{'403':{'content':{'application/problem+json':{'schema':{'type':'object','properties':props,'required':['type','title','balance','accounts'],'additionalProperties':False}}}}}}}}}).encode()
with tempfile.TemporaryDirectory() as d:
 d=pathlib.Path(d)
 def run(n,can,schema=None,status='403',media='application/problem+json'):
  cmd=[sys.executable,str(P/'review.py'),'--route','/archive-example','--method','post','--status',status,'--media',media]
  for k,blob in [('contract',schema or contract(props)),('baseline',base),('candidate',can)]:
   f=d/k;f.write_bytes(blob);cmd+=['--'+k,str(f),'--'+k+'-sha',hashlib.sha256(blob).hexdigest()]
  out=d/n;r=subprocess.run(cmd+['--receipt',str(out)],capture_output=True)
  return r.returncode,json.loads(out.read_bytes()) if out.exists() else None
 b=json.dumps({**v,'balance':'30','accounts':['/opaque',False]}).encode()
 rc,r=run('drift',b);assert rc==1 and {tuple(x) for x in r['candidate']}=={('/balance','wrong_type'),('/accounts/1','wrong_type')}
 rc,r=run('recover',base);assert rc==0 and r['selector']['media']=='application/problem+json'
 assert run('absent_unsupported',base,contract({**props,'optional':{'type':'string','pattern':'a'}}))==(2,None)
 assert run('wrong_status',base,status='200')==(2,None)
 assert run('wrong_media',base,media='application/json')==(2,None)
 print('RFC 9457 exact archived 403 problem JSON: independent matched local schema; typed drift held, restoration passed; unsupported absent schema, bad status and media rejected.')
