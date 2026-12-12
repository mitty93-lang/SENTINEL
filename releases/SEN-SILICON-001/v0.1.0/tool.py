# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Compare two previously acquired local firmware evidence files."""
import argparse,hashlib,json,os,stat,sys
from pathlib import Path

CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
LIMIT=2**31
MAX_RANGES=10000


def identity(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns


def open_evidence(p):
    a=p.lstat()
    if not stat.S_ISREG(a.st_mode) or a.st_size>LIMIT:raise ValueError("expected regular evidence file up to 2 GiB")
    flags=os.O_RDONLY|getattr(os,"O_BINARY",0)|getattr(os,"O_NOFOLLOW",0)|getattr(os,"O_NONBLOCK",0)
    stream=os.fdopen(os.open(p,flags),"rb")
    try:
        b=os.fstat(stream.fileno())
        if not stat.S_ISREG(b.st_mode) or identity(a)!=identity(b):
            raise ValueError("file changed while opening")
    except BaseException:
        stream.close();raise
    return stream,b


def compare(left,right,block=4096):
    if type(block) is not int or not 256<=block<=1048576:raise ValueError("block size must be 256 through 1048576")
    st_left,la=open_evidence(left)
    with st_left as a:
        st_right,rb=open_evidence(right)
        with st_right as b:
            h1,h2=hashlib.sha256(),hashlib.sha256()
            offset=changed=different=0
            ranges=[];truncated=False
            end=max(la.st_size,rb.st_size)
            while offset<end:
                al=max(0,min(block,la.st_size-offset));bl=max(0,min(block,rb.st_size-offset))
                x,y=a.read(al),b.read(bl)
                if len(x)!=al or len(y)!=bl:raise ValueError("file truncated while reading")
                h1.update(x);h2.update(y)
                if x!=y:
                    changed+=1
                    different+=sum(u!=v for u,v in zip(x,y))+abs(len(x)-len(y))
                    finish=offset+max(len(x),len(y))
                    if ranges and ranges[-1]["end_exclusive"]==offset and not truncated:
                        ranges[-1]["end_exclusive"]=finish
                    elif len(ranges)<MAX_RANGES:
                        ranges.append({"start":offset,"end_exclusive":finish})
                    else:truncated=True
                offset+=block
            if a.read(1) or b.read(1) or identity(os.fstat(a.fileno()))!=identity(la) or identity(os.fstat(b.fileno()))!=identity(rb):
                raise ValueError("file changed while reading")
            if identity(left.lstat())!=identity(la) or identity(right.lstat())!=identity(rb):
                raise ValueError("path changed while reading")
    return {"baseline":{"size_bytes":la.st_size,"sha256":h1.hexdigest()},
            "candidate":{"size_bytes":rb.st_size,"sha256":h2.hexdigest()},
            "block_bytes":block,"match":different==0,"changed_blocks":changed,
            "different_bytes_by_offset":different,"changed_block_ranges":ranges,"ranges_truncated":truncated}


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("baseline",type=Path);p.add_argument("candidate",type=Path)
    p.add_argument("--block-bytes",type=int,default=4096)
    a=p.parse_args()
    try:r=compare(a.baseline,a.candidate,a.block_bytes)
    except (OSError,ValueError) as e:
        print(f"comparison failed: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True))
    return 0 if r["match"] else 1


if __name__=="__main__":
    sys.exit(main())
