# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Check an HMAC-SHA-2 profile and run local known-answer test vectors."""
import argparse,hashlib,hmac,json,re,sys
from pathlib import Path
CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
ALLOWED={"sha256","sha384","sha512"}


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate key: "+k)
        out[k]=v
    return out


def decode(v,label,min_len=0):
    if not isinstance(v,str) or len(v)%2 or not re.fullmatch(r"[0-9a-fA-F]*",v) or len(v)//2<min_len:
        raise ValueError("invalid hexadecimal "+label)
    return bytes.fromhex(v)


def check(d):
    if not isinstance(d,dict) or d.get("schema")!="sentinel.hmac-known-answer.v1":
        raise ValueError("unexpected profile schema")
    algo=d.get("algorithm")
    if not isinstance(algo,str) or algo not in ALLOWED:raise ValueError("unsupported algorithm")
    width=d.get("tag_bytes")
    size=hashlib.new(algo).digest_size
    if type(width) is not int or not 16<=width<=size:raise ValueError("tag_bytes must be between 16 and the digest size")
    vs=d.get("vectors")
    if not isinstance(vs,list) or not 1<=len(vs)<=1000:raise ValueError("expected 1 to 1000 vectors")
    seen=set();out=[]
    for v in vs:
        if not isinstance(v,dict) or not isinstance(v.get("id"),str) or not v["id"].strip() or len(v["id"])>160 or v["id"] in seen:
            raise ValueError("invalid or duplicate vector ID")
        seen.add(v["id"])
        key=decode(v.get("key_hex"),"key",1)
        msg=decode(v.get("message_hex"),"message")
        tag=decode(v.get("expected_tag_hex"),"expected tag")
        if len(tag)!=width:raise ValueError("expected tag length differs from profile")
        calculated=hmac.digest(key,msg,algo)[:width]
        out.append({"id":v["id"],"match":hmac.compare_digest(calculated,tag)})
    return {"algorithm":algo,"tag_bytes":width,"passed":all(v["match"] for v in out),"vectors":out}


def main():
    print(CREDIT,file=sys.stderr);p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("profile",type=Path);a=p.parse_args()
    try:
        if not a.profile.is_file() or a.profile.stat().st_size>4*1024*1024:raise ValueError("expected local JSON up to 4 MiB")
        r=check(json.loads(a.profile.read_text(encoding="utf-8-sig"),object_pairs_hook=unique))
    except (OSError,ValueError,RecursionError) as e:
        print(f"profile error: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True))
    return 0 if r["passed"] else 1


if __name__=="__main__":
    sys.exit(main())
