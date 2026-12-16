# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Produce a private output-cleared notebook draft without executing cells."""
import argparse,hashlib,json,re,sys
from pathlib import Path
def need(x,m):
 if not x:raise ValueError(m)
def unique(seq):
 d={}
 for k,v in seq:need(k not in d,'duplicate key');d[k]=v
 return d
def ordered(d):
 return (json.dumps(d,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def normalize(n):
 need(type(n) is dict and set(n)=={'cells','metadata','nbformat','nbformat_minor'} and n['nbformat']==4 and type(n['nbformat_minor']) is int and 5<=n['nbformat_minor']<=6,'unsupported notebook version or shape')
 cells=n['cells'];need(type(cells) is list and len(cells)<=1000 and type(n['metadata']) is dict,'invalid notebook metadata or cells')
 ids=set();blocks=[];output_count=0; new=[]
 for i,c in enumerate(cells):
  need(type(c) is dict and {'cell_type','id','source','metadata'}<=set(c),'invalid cell')
  k=c['cell_type'];ident=c['id'];src=c['source']
  need(k in ('code','markdown','raw') and type(ident) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,64}',ident) and ident not in ids and type(c['metadata']) is dict,'invalid type or cell ID');ids.add(ident)
  need(type(src) is str or (type(src) is list and all(type(x) is str for x in src)),'malformed source')
  recognized={'cell_type','id','source','metadata'}
  if k=='markdown':recognized.add('attachments')
  if k=='code':
   recognized|={'outputs','execution_count'}
   need(type(c.get('outputs')) is list and (c.get('execution_count') is None or type(c['execution_count']) is int),'invalid code output')
   output_count+=len(c['outputs'])
  need(set(c)<=recognized,'unsupported top-level cell field')
  if k=='raw':blocks.append({'cell':i+1,'reason':'raw_cell_requires_manual_review'})
  if c.get('attachments'):blocks.append({'cell':i+1,'reason':'attachments_require_manual_review'})
  x=dict(cell_type=k,id=ident,source=src,metadata={})
  if k=='code':x.update(outputs=[],execution_count=None)
  new.append(x)
 return dict(nbformat=n['nbformat'],nbformat_minor=n['nbformat_minor'],metadata={},cells=new),blocks,output_count
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('notebook',type=Path);p.add_argument('receipt',type=Path);p.add_argument('--sha',required=True);a=p.parse_args()
 try:
  need(a.notebook.is_file() and not a.notebook.is_symlink(),'regular saved file required')
  with a.notebook.open('rb') as f:b=f.read(2_000_001)
  need(len(b)<=2_000_000 and hashlib.sha256(b).hexdigest()==a.sha,'saved input digest or size')
  n=json.loads(b,object_pairs_hook=unique,parse_constant=lambda c:(_ for _ in ()).throw(ValueError('nonfinite numeric')))
  z,hold,count=normalize(n)
  r=dict(status='manual_review' if hold else 'source_review_required',source_sha256=a.sha,blocks=hold,draft=None if hold else z,removed_output_items=0 if hold else count)
  with a.receipt.open('xb') as f:f.write(ordered(r))
  return int(bool(hold))
 except (ValueError,OSError,RecursionError,TypeError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__': sys.exit(main())
