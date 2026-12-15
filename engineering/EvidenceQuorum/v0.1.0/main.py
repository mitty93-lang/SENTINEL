# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""EvidenceQuorum | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
Input [required votes, control-to-reviewers map]. Return votes missing per control after removing repeated names. Counts supplied evidence only."""
import json,sys

def solve(x):

 q,d=x
 if type(q)!=int or q<1 or type(d)!=dict or not d:raise ValueError
 out={}
 for k,v in d.items():
  if not k.strip() or type(v)!=list or any(type(i)!=str or not i.strip() for i in v):raise ValueError
  out[k]=max(0,q-len(set(i.strip() for i in v)))
 return out

if __name__=='__main__':
 print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/SENTINEL | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
 try:print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
 except (KeyError,IndexError,ValueError,TypeError,OverflowError):sys.exit("Invalid input")
