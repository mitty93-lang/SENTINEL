# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Inspect PNG container metadata and integrity without decoding pixels."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
LIMIT = 8 * 1024 * 1024


def pairs(obj):
    data = {}
    for k,v in obj:
        if k in data:
            raise ValueError("Duplicate JSON field")
        data[k] = v
    return data

def read(path):
    fd = os.open(path, os.O_RDONLY | getattr(os,"O_NONBLOCK",0) | getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("Input must be a regular file")
        raw = file.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Input exceeds 8 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs), sha256(raw).hexdigest()

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

def day(value):
    value=word(value,r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
    return date.fromisoformat(value)

import struct
from zlib import crc32
SIGNATURE=bytes.fromhex("89504e470d0a1a0a")
MAX=32*1024*1024
DEPTHS={0:{1,2,4,8,16},2:{8,16},3:{1,2,4,8},4:{8,16},6:{8,16}}
def file_bytes(path):
    fd=os.open(path,os.O_RDONLY|getattr(os,"O_NONBLOCK",0)|getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Expected regular file")
        data=stream.read(MAX+1)
    if len(data)>MAX:
        raise ValueError("PNG exceeds 32 MiB")
    return data

def inspect(data):
    if not data.startswith(SIGNATURE):
        raise ValueError("Invalid PNG signature")
    source=memoryview(data); i=8
    header=None; types=Counter(); idat_bytes=0; chunks=0
    palette=False; idat=False; closed=False; consumed=False
    restrictions={"acTL","fcTL","fdAT"}
    while i<len(data):
        if consumed:
            raise ValueError("Data follows IEND")
        if chunks>=20000 or len(data)-i<12:
            raise ValueError("Too many chunks or truncated chunk header")
        n=struct.unpack_from(">I",source,i)[0]
        tag=bytes(source[i+4:i+8])
        if not re.fullmatch(rb"[A-Za-z]{4}",tag) or not 65<=tag[2]<=90:
            raise ValueError("Invalid chunk type")
        k=tag.decode("ascii"); end=i+8+n
        if end+4>len(data):
            raise ValueError("Chunk length exceeds remaining file")
        if crc32(source[i+4:end])!=struct.unpack_from(">I",source,end)[0]:
            raise ValueError("Chunk CRC mismatch")
        if not header and k!="IHDR":
            raise ValueError("IHDR must be first")
        if k in restrictions or (65<=tag[0]<=90 and k not in ("IHDR","PLTE","IDAT","IEND")):
            raise ValueError("Unsupported animation or critical chunk")
        if k=="IHDR":
            if header or n!=13:
                raise ValueError("Invalid IHDR")
            w,h,d,c,comp,filt,inter=struct.unpack_from(">IIBBBBB",source,i+8)
            if not 1<=w<=2147483647 or not 1<=h<=2147483647 or d not in DEPTHS.get(c,set()) or comp or filt or inter not in (0,1):
                raise ValueError("Invalid PNG header values")
            header=dict(width=w,height=h,bit_depth=d,color_type=c,interlace=inter)
        elif k=="PLTE":
            if palette or idat or not 3<=n<=768 or n%3 or header["color_type"] in (0,4):
                raise ValueError("Invalid PLTE")
            if header["color_type"]==3 and n//3>1<<header["bit_depth"]:
                raise ValueError("Palette exceeds indexed color bit depth")
            palette=True
        elif k=="IDAT":
            if closed or (header["color_type"]==3 and not palette):
                raise ValueError("Nonconsecutive IDAT or missing indexed palette")
            idat=True; idat_bytes+=n
        elif k=="IEND":
            if n or not idat or not idat_bytes:
                raise ValueError("Invalid IEND or empty image data")
            consumed=True
        if k!="IDAT" and idat:
            closed=True
        types[k]+=1; chunks+=1; i=end+4
    if not consumed:
        raise ValueError("Missing IEND")
    return dict(header=header,chunk_counts=dict(sorted(types.items())),compressed_data_bytes=idat_bytes,
                file_bytes=len(data),input_sha256=sha256(data).hexdigest())
def main():
    p=argparse.ArgumentParser(description=__doc__,epilog=CREDIT); p.add_argument("image",type=Path); a=p.parse_args()
    print(CREDIT,file=sys.stderr)
    try:
        result=inspect(file_bytes(a.image))
    except (OSError,ValueError,struct.error) as exc:
        print(f"Invalid or unsupported PNG: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0
if __name__=="__main__":
    sys.exit(main())
