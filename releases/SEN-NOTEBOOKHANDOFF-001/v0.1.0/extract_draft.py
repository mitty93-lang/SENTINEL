# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,json,sys
from pathlib import Path
from notebook import normalize,ordered,unique,need
def main():
 p=argparse.ArgumentParser(description='Extract a pinned, output-cleared offline review draft')
 p.add_argument('receipt',type=Path);p.add_argument('draft',type=Path);p.add_argument('--receipt-sha',required=True);a=p.parse_args()
 try:
  need(a.receipt.is_file() and not a.receipt.is_symlink(),'regular receipt required')
  with a.receipt.open('rb') as f:b=f.read(4_000_001)
  need(len(b)<=4_000_000 and hashlib.sha256(b).hexdigest()==a.receipt_sha,'receipt pin mismatch')
  r=json.loads(b,object_pairs_hook=unique)
  need(type(r) is dict and r.get('status')=='source_review_required' and r.get('blocks')==[],'no draft eligible for extraction')
  original=r.get('draft');normalized,blocked,count=normalize(original)
  need(not blocked and count==0 and ordered(normalized)==ordered(original),'draft is not output-cleared')
  with a.draft.open('xb') as f:f.write(ordered(normalized))
  return 0
 except (OSError,ValueError,TypeError,RecursionError,AttributeError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
