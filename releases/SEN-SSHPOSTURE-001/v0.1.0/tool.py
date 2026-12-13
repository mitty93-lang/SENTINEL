# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""CipherLedger: audit locally exported OpenSSH client algorithm settings."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ATTR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
FAMILIES=("ciphers","macs","kexalgorithms","hostkeyalgorithms","pubkeyacceptedalgorithms")
ALGORITHM=re.compile(r"[a-zA-Z0-9][a-zA-Z0-9@._+-]{0,127}",re.ASCII)


def read(path):
    with Path(path).open("rb") as f:
        data=f.read(1_048_577)
    if len(data)>1_048_576:
        raise ValueError("Input exceeds 1 MiB.")
    return data


def distinct(values):
    if (not isinstance(values,list) or not 1<=len(values)<=128 or
        any(not isinstance(a,str) or ALGORITHM.fullmatch(a) is None for a in values) or len(values)!=len(set(values))):
        raise ValueError("Provide 1–128 distinct literal algorithm names per list.")
    return values


def ssh_config(raw):
    settings={}
    for line in raw.decode("utf-8").splitlines():
        parts=line.split(None,1)
        if not parts or parts[0].lower() not in FAMILIES:
            continue
        family=parts[0].lower()
        if family in settings or len(parts)!=2:
            raise ValueError("Duplicate or empty algorithm family: "+family)
        settings[family]=distinct(parts[1].split(","))
    if not settings:
        raise ValueError("No effective algorithm settings found.")
    return settings


def unique(pairs):
    out={}
    for key,value in pairs:
        if key in out:
            raise ValueError("Duplicate JSON key.")
        out[key]=value
    return out


def policy(raw):
    data=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if not isinstance(data,dict) or set(data)!={"profile","families"} or not isinstance(data["profile"],str) or not ALGORITHM.fullmatch(data["profile"]):
        raise ValueError("Expected profile identifier and a families map.")
    families=data["families"]
    if not isinstance(families,dict) or not families or set(families)-set(FAMILIES):
        raise ValueError("Use only documented algorithm families.")
    for family,rule in families.items():
        if not isinstance(rule,dict) or "allow" not in rule or set(rule)-{"allow","require_any","preferred_first"}:
            raise ValueError("Rules require allow and may set require_any or preferred_first.")
        allowed=set(distinct(rule["allow"]))
        for optional in ("require_any","preferred_first"):
            if optional in rule and not set(distinct(rule[optional]))<=allowed:
                raise ValueError(f"{optional} must be a subset of allow for {family}.")
    return data


def assess(raw,policy_raw,baseline_raw=None):
    current=ssh_config(raw)
    p=policy(policy_raw)
    baseline=ssh_config(baseline_raw) if baseline_raw is not None else None
    finding=[]
    for family,rules in sorted(p["families"].items()):
        live=current.get(family)
        if live is None:
            finding.append({"family":family,"code":"missing_family"})
            continue
        extra=list(a for a in live if a not in rules["allow"])
        if extra:
            finding.append({"family":family,"code":"not_allowed","algorithms":extra})
        if "require_any" in rules and not set(live)&set(rules["require_any"]):
            finding.append({"family":family,"code":"required_candidate_missing"})
        if "preferred_first" in rules and live[0] not in rules["preferred_first"]:
            finding.append({"family":family,"code":"first_choice_not_preferred","algorithm":live[0]})
    result={"profile":p["profile"],"effective_sha256":hashlib.sha256(raw).hexdigest(),
           "policy_sha256":hashlib.sha256(policy_raw).hexdigest(),"checked_families":sorted(p["families"]),
           "findings":finding,"pass":not finding,"attribution":ATTR}
    if baseline is not None:
        changes=[]
        for family in sorted(p["families"]):
            before=baseline.get(family,[])
            after=current.get(family,[])
            if before!=after:
                changes.append({"family":family,"added":[a for a in after if a not in before],
                                "removed":[a for a in before if a not in after],
                                "preference_order_changed":[a for a in before if a in after]!=[a for a in after if a in before]})
        result.update(baseline_sha256=hashlib.sha256(baseline_raw).hexdigest(),changes=changes)
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("effective",help="Saved effective settings from an authorized OpenSSH client")
    parser.add_argument("policy",help="Approved policy JSON")
    parser.add_argument("--baseline",help="Earlier effective-settings export")
    a=parser.parse_args()
    try:
        report=assess(read(a.effective),read(a.policy),read(a.baseline) if a.baseline else None)
    except (OSError,ValueError,RecursionError) as err:
        parser.exit(2,"cipherledger: "+str(err)+"\n")
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0 if report["pass"] else 1


if __name__=="__main__":
    sys.exit(main())
