# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""ClockTally: offline policy gate for Chrony time-client configuration."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import shlex
import sys

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
CAP=256*1024
LABEL=re.compile(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?",re.ASCII)
FLAGS={"auto_offline","burst","iburst","ipv4","ipv6","noselect","nts","offline","prefer","require","trust","xleave"}
ARGS={"asymmetry","certset","filter","key","maxdelay","maxdelaydevratio","maxdelayquant","maxdelayratio","maxpoll","minpoll","minsamples","maxsamples","mindelay","offset","port","presend","polltarget","precision","version","maxsources","ntsport"}


def host(value):
    if not isinstance(value,str) or not 1<=len(value)<=253 or not value.isascii():
        raise ValueError("Invalid source address.")
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        v=value.removesuffix(".")
        if not v or all(c.isdigit() or c=="." for c in v) or not all(LABEL.fullmatch(x) for x in v.split(".")):
            raise ValueError("Invalid source address.") from None
        return v.lower()


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("Duplicate policy key.")
        d[k]=v
    return d


def policy(raw):
    if len(raw)>CAP:
        raise ValueError("Policy exceeds 256 KiB.")
    p=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if type(p) is not dict or set(p)!={"allowed_sources","minimum_sources","require_nts","client_only"}:
        raise ValueError("Invalid policy fields.")
    values=p["allowed_sources"]
    minimum=p["minimum_sources"]
    if (type(values) is not list or not 1<=len(values)<=100 or type(minimum) is not int or
            not 1<=minimum<=len(values) or type(p["require_nts"]) is not bool or type(p["client_only"]) is not bool):
        raise ValueError("Invalid policy values.")
    accepted=set()
    for row in values:
        if type(row) is not dict or set(row)!={"mode","host"} or row["mode"] not in ("server","pool"):
            raise ValueError("Policy sources must be server or pool.")
        pair=(row["mode"],host(row["host"]))
        if pair in accepted:
            raise ValueError("Duplicate normalized policy source.")
        accepted.add(pair)
    return p,accepted


def source_flags(tokens):
    flags=set()
    i=0
    while i<len(tokens):
        op=tokens[i]
        if op in FLAGS and op not in flags:
            flags.add(op)
            i+=1
        elif op in ARGS and op not in flags and i+1<len(tokens) and re.fullmatch(r"[-+]?[0-9]+(?:\.[0-9]+)?",tokens[i+1],re.ASCII):
            flags.add(op)
            i+=2
        else:
            raise ValueError("Unsupported, duplicate or malformed source option.")
    return flags


def audit(conf, rules):
    if len(conf)>CAP:
        raise ValueError("Configuration exceeds 256 KiB.")
    p,allowed=policy(rules)
    seen=set(); conforming=set(); findings=[]; port=None; count=0
    def add(code,line=None):
        findings.append({"code":code,"line":line})
    for n,line in enumerate(conf.decode("utf-8-sig").splitlines(),1):
        if len(line)>4096:
            raise ValueError(f"Overlong line {n}.")
        clear=line.strip()
        if not clear or clear[0] in "#%;!":
            continue
        first=clear.split(None,1)[0].lower()
        tracked={"server","pool","peer","include","confdir","sourcedir","allow","port","refclock"}
        if first not in tracked:
            continue
        try:
            name,*values=shlex.split(clear,comments=True,posix=True)
        except ValueError as e:
            raise ValueError(f"Malformed tracked directive on line {n}.") from e
        command=name.lower()
        if command in {"include","confdir","sourcedir"}:
            add("external_configuration_not_reviewed",n)
        elif command in {"peer","refclock"}:
            add("source_mode_not_approved",n)
        elif command=="allow" and p["client_only"]:
            add("serving_allow_present",n)
        elif command=="port":
            if (len(values)!=1 or not re.fullmatch(r"[0-9]{1,5}",values[0]) or int(values[0])>65535 or port is not None):
                raise ValueError(f"Invalid or repeated local port on line {n}.")
            port=int(values[0])
        elif command in {"server","pool"}:
            if not values:
                raise ValueError(f"Missing source address on line {n}.")
            try:
                address=host(values[0]);flags=source_flags(values[1:])
            except ValueError as e:
                raise ValueError(f"Invalid source directive on line {n}: {e}") from e
            count+=1
            pair=(command,address)
            if pair in seen:
                add("duplicate_source",n)
            seen.add(pair)
            if pair not in allowed:
                add("source_not_approved",n)
            elif "noselect" in flags:
                add("source_disabled_for_selection",n)
            elif p["require_nts"] and "nts" not in flags:
                add("nts_not_declared",n)
            else:
                conforming.add(pair)
    if p["client_only"] and port!=0:
        add("port_zero_not_declared")
    if len(conforming)<p["minimum_sources"]:
        add("approved_source_minimum_not_met")
    return {"pass":not findings,"findings":findings,"declared_sources":count,"qualifying_sources":len(conforming),
            "policy_sha256":hashlib.sha256(rules).hexdigest(),"configuration_sha256":hashlib.sha256(conf).hexdigest(),
            "attribution":CREDIT}


def read(path):
    with Path(path).open("rb") as f:
        return f.read(CAP+1)


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("config");p.add_argument("policy")
    a=p.parse_args()
    try:
        r=audit(read(a.config),read(a.policy))
    except (OSError,ValueError,RecursionError) as e:
        p.exit(2,f"clocktally: {e}\n")
    print(json.dumps(r,sort_keys=True,indent=2))
    return int(not r["pass"])


if __name__=="__main__":
    sys.exit(main())
