# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Normalize authorized local inventory CSV to deterministic JSONL."""
import argparse,csv,ipaddress,json,sys
from pathlib import Path
CREDIT="SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY | https://github.com/mitty93-lang/SENTINEL"
ALIASES={"id":("id","asset_id","device_id"),"host":("host","hostname","computer_name"),
         "address":("address","ip","ip_address"),"owner":("owner","asset_owner"),"tags":("tags","labels")}


def normalize(file):
    reader=csv.reader(file,strict=True)
    header=next(reader,[])
    names=[x.strip().lower().replace(" ","_") for x in header]
    if not names or any(not x for x in names) or len(names)!=len(set(names)):
        raise ValueError("empty or duplicate CSV headers")
    indexes={}
    for key,aliases in ALIASES.items():
        matches=[names.index(x) for x in aliases if x in names]
        if len(matches)>1:
            raise ValueError("ambiguous aliases for "+key)
        if matches:
            indexes[key]=matches[0]
    if not {"id","host"}<=indexes.keys():
        raise ValueError("asset ID and hostname columns are required")
    out={}
    for row in reader:
        if len(out)>=50000 or len(row)!=len(names):
            raise ValueError(f"row limit or field count mismatch at line {reader.line_num}")
        def get(key):
            return row[indexes[key]].strip() if key in indexes else ""
        key,host,ip,owner,tags=(get(k) for k in ALIASES)
        if not key or not host or key in out or any(len(v)>2048 for v in (key,host,ip,owner,tags)):
            raise ValueError(f"invalid or duplicate asset at line {reader.line_num}")
        if ip:
            try: ip=str(ipaddress.ip_address(ip))
            except ValueError: raise ValueError(f"invalid IP address at line {reader.line_num}") from None
        out[key]={"asset_id":key,"hostname":host.rstrip(".").lower(),"ip_address":ip or None,
                  "owner":owner or None,"tags":sorted({v.strip() for v in tags.split(";") if v.strip()})}
        if not out[key]["hostname"]:
            raise ValueError(f"empty hostname at line {reader.line_num}")
    return [out[k] for k in sorted(out)]


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    a=parser.parse_args()
    try:
        if not a.csv.is_file() or a.csv.stat().st_size>16*1024*1024:
            raise ValueError("expected a regular CSV file up to 16 MiB")
        with a.csv.open(encoding="utf-8-sig",newline="") as f: rows=normalize(f)
    except (ValueError,OSError,csv.Error) as e:
        print(f"invalid inventory: {e}",file=sys.stderr)
        return 2
    for row in rows: print(json.dumps(row,sort_keys=True))
    print(f"Normalized {len(rows)} asset(s).",file=sys.stderr)
    return 0


if __name__=="__main__":
    sys.exit(main())
