# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""RadioPolicy: offline hostapd personal Wi-Fi policy checks."""
import argparse
import csv
import io
import json
from pathlib import Path
import re

ATTR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
CAP=1024*1024
FIELDS={"wpa","wpa_key_mgmt","ieee80211w","wpa_pairwise","rsn_pairwise","wps_state"}
KEY=re.compile(r"[a-zA-Z0-9_.-]{1,100}",re.ASCII)
WORD=re.compile(r"[a-zA-Z0-9_+-]{1,45}",re.ASCII)
CIPHERS={"CCMP","CCMP-256","GCMP","GCMP-256"}
SAE={"SAE","FT-SAE"}
OLD={"WPA-PSK","FT-PSK","WPA-PSK-SHA256"}


def read(path):
    with Path(path).open("rb") as f:
        data=f.read(CAP+1)
    if len(data)>CAP:raise ValueError("Configuration exceeds 1 MiB.")
    return data


def parse(data):
    if len(data)>CAP:raise ValueError("Configuration exceeds 1 MiB.")
    if b"\0" in data:raise ValueError("Unexpected NUL byte.")
    sections=[{}]; primary=False
    for line_no,line in enumerate(data.decode("utf-8-sig").splitlines(),1):
        line=line.strip()
        if not line or line.startswith("#"):continue
        key,sep,value=line.partition("=")
        key=key.strip()
        if not sep or not KEY.fullmatch(key):raise ValueError(f"Malformed setting at line {line_no}.")
        if key=="include":raise ValueError(f"Use an expanded local export; include at line {line_no} was not followed.")
        if key=="interface":
            if primary or len(sections)>1 or not value.strip():raise ValueError(f"Invalid interface declaration at line {line_no}.")
            primary=True
        if key=="bss":
            if not value.strip() or len(sections)>=128:raise ValueError(f"Empty or excess BSS at line {line_no}.")
            sections.append({})
        if key not in FIELDS:continue
        if key in sections[-1]:raise ValueError(f"Duplicate reviewed directive at line {line_no}.")
        # Review explicit settings; do not inherit a value from a preceding BSS.
        value=re.split(r"\s+#",value,1)[0].strip()
        if key in {"wpa","ieee80211w","wps_state"}:
            if value not in ({"0","1","2","3"} if key=="wpa" else {"0","1","2"}):
                raise ValueError(f"Invalid reviewed numeric setting at line {line_no}.")
            value=int(value)
        else:
            items=value.split()
            if not 1<=len(items)<=20 or not all(WORD.fullmatch(a) for a in items) or len(items)!=len(set(items)):
                raise ValueError(f"Invalid reviewed algorithm list at line {line_no}.")
            value=tuple(items)
        sections[-1][key]=value
    if not primary and len(sections)==1 and not sections[0]:
        raise ValueError("No access point configuration was found.")
    return sections


def inspect(data,profile):
    if profile not in ("sae-only","sae-transition"):
        raise ValueError("Unknown review profile.")
    bss=[]
    for i,row in enumerate(parse(data),1):
        counts=[]
        def add(field,code):
            counts.append({"field":field,"code":code})
        if row.get("wpa")!=2:add("wpa","require_explicit_rsn_only")
        mgmt=set(row.get("wpa_key_mgmt",()))
        if not mgmt&SAE:add("wpa_key_mgmt","require_explicit_sae")
        if mgmt-SAE-(OLD if profile=="sae-transition" else set()):
            add("wpa_key_mgmt","key_management_outside_profile")
        minimum=1 if profile=="sae-transition" and mgmt&OLD else 2
        if row.get("ieee80211w",0)<minimum:add("ieee80211w","management_frame_protection_required")
        if "rsn_pairwise" not in row:add("rsn_pairwise","declare_rsn_ciphers_explicitly")
        elif set(row["rsn_pairwise"])-CIPHERS:add("rsn_pairwise","cipher_outside_profile")
        if "wpa_pairwise" in row and set(row["wpa_pairwise"])-CIPHERS:add("wpa_pairwise","legacy_cipher_declaration")
        if row.get("wps_state",0)!=0:add("wps_state","disable_enrollment_for_this_profile")
        bss.append({"bss_ordinal":i,"passed":not counts,"findings":counts})
    return {"schema":"sentinel.radio-policy.v1","profile":profile,
            "attribution":ATTR,"pass":all(x["passed"] for x in bss),"bss":bss}


def to_csv(result):
    s=io.StringIO(newline="")
    w=csv.writer(s,lineterminator="\n")
    w.writerow(["profile","bss_ordinal","status","field","finding"])
    for row in result["bss"]:
        if row["passed"]:w.writerow([result["profile"],row["bss_ordinal"],"pass","",""])
        for f in row["findings"]:w.writerow([result["profile"],row["bss_ordinal"],"review",f["field"],f["code"]])
    return s.getvalue()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("config")
    p.add_argument("--profile",choices=["sae-only","sae-transition"],default="sae-only")
    p.add_argument("--format",choices=["json","csv"],default="json")
    a=p.parse_args()
    try:out=inspect(read(a.config),a.profile)
    except (ValueError,OSError) as e:p.exit(2,"radio-policy: "+str(e)+"\n")
    print(to_csv(out) if a.format=="csv" else json.dumps(out,sort_keys=True,indent=2),end="" if a.format=="csv" else "\n")
    return int(not out["pass"])


if __name__=="__main__":
    raise SystemExit(main())
