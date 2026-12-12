# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Hash user-supplied local files without executing or parsing them."""
import argparse,hashlib,json,os,stat,sys
from datetime import datetime,timezone
from pathlib import Path

CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"


def stamp(s):
    return s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns


def record(path):
    original=path.lstat()
    if not stat.S_ISREG(original.st_mode):
        raise ValueError(f"{path.name}: not a regular file")
    flags=os.O_RDONLY|os.O_BINARY if hasattr(os,"O_BINARY") else os.O_RDONLY
    for n in ("O_NOFOLLOW","O_NONBLOCK"):
        flags|=getattr(os,n,0)
    fd=os.open(path,flags)
    with os.fdopen(fd,"rb") as stream:
        before=os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or stamp(before)!=stamp(original):
            raise ValueError(f"{path.name}: file changed before reading")
        digest=hashlib.sha256()
        left=before.st_size
        while left:
            chunk=stream.read(min(left,1024*1024))
            if not chunk:
                raise ValueError(f"{path.name}: truncated while reading")
            digest.update(chunk)
            left-=len(chunk)
        if stream.read(1) or stamp(os.fstat(stream.fileno()))!=stamp(before) or stamp(path.lstat())!=stamp(before):
            raise ValueError(f"{path.name}: file changed while reading")
    return {"name":path.name,"size_bytes":before.st_size,"sha256":digest.hexdigest(),
            "modified_utc":datetime.fromtimestamp(before.st_mtime_ns//1_000_000_000,timezone.utc).isoformat(),
            "modified_unix_ns":before.st_mtime_ns}


def inventory(paths):
    names=set()
    for p in paths:
        k=p.name.casefold()
        if k in names: raise ValueError("duplicate basenames; use distinct filenames")
        names.add(k)
    return {"schema":"sentinel.file-evidence.v1","files":[record(p) for p in sorted(paths,key=lambda p:p.name.casefold())]}


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs="+",type=Path)
    a=parser.parse_args()
    try:
        report=inventory(a.files)
    except (OSError,ValueError,OverflowError) as e:
        print(f"evidence error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True))
    return 0


if __name__=="__main__":
    sys.exit(main())
