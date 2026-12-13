# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""IssuerPin: audit saved OpenID Provider discovery metadata offline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
CAP=1024*1024
HOST=re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+", re.ASCII)
LABEL=re.compile(r"[A-Za-z0-9][A-Za-z0-9_+.-]{0,79}", re.ASCII)
ENDPOINTS=("authorization_endpoint","token_endpoint","jwks_uri","userinfo_endpoint","end_session_endpoint","revocation_endpoint","introspection_endpoint")
MANDATORY=set(ENDPOINTS[:3])


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("Duplicate JSON field.")
        d[k]=v
    return d


def raw_json(raw):
    if len(raw)>CAP:
        raise ValueError("Input exceeds 1 MiB.")
    result=json.loads(raw.decode("utf-8"),object_pairs_hook=unique)
    if type(result) is not dict:
        raise ValueError("JSON input must be an object.")
    return result


def url_host(s):
    if not isinstance(s,str) or not 1<=len(s)<=2048 or not s.isascii() or any(ord(c)<=32 or ord(c)==127 for c in s) or "\\" in s or "?" in s or "#" in s:
        raise ValueError("Invalid HTTPS endpoint.")
    try:
        p=urlsplit(s)
        if (not s.startswith("https://") or p.username is not None or p.password is not None or
                p.port not in (None,443) or not p.hostname or not HOST.fullmatch(p.hostname) or
                p.netloc.lower() not in (p.hostname,p.hostname+":443")):
            raise ValueError
        if p.path and not p.path.startswith("/"):
            raise ValueError
        return p.hostname
    except ValueError as e:
        raise ValueError("Invalid HTTPS endpoint.") from e


def labels(value, combined=False):
    if type(value) is not list or not 1<=len(value)<=100 or not all(isinstance(v,str) and 1<=len(v)<=160 and all(LABEL.fullmatch(x) for x in (v.split(" ") if combined else [v])) for v in value):
        raise ValueError("Expected a nonempty string list.")
    if len(set(value))!=len(value):
        raise ValueError("Duplicate list entry.")
    return set(value)


def policy(raw):
    p=raw_json(raw)
    keys={"issuer","allowed_endpoint_hosts","allowed_signing_algorithms","require_pkce_s256"}
    if set(p)!=keys or type(p["require_pkce_s256"]) is not bool:
        raise ValueError("Invalid policy fields.")
    url_host(p["issuer"])
    h=labels(p["allowed_endpoint_hosts"])
    if not all(HOST.fullmatch(v) for v in h):
        raise ValueError("Policy requires literal lowercase endpoint hosts, not wildcard or uppercase names.")
    a=labels(p["allowed_signing_algorithms"])
    if any(v.lower()=="none" for v in a):
        raise ValueError("Policy cannot allow unsigned ID tokens.")
    return p,h,a


def audit(meta, rules):
    p, hosts, approved=policy(rules)
    d=raw_json(meta)
    findings=[]
    def add(field,code):
        findings.append({"field":field,"code":code})
    if d.get("issuer")!=p["issuer"]:
        add("issuer","issuer_mismatch")
    for e in ENDPOINTS:
        if e not in d:
            if e in MANDATORY:
                add(e,"missing_endpoint")
            continue
        try:
            host=url_host(d[e])
        except ValueError:
            add(e,"invalid_endpoint")
            continue
        if host not in hosts:
            add(e,"host_not_approved")
    def required(field,word,combined=False):
        try:
            vals=labels(d.get(field),combined)
        except ValueError:
            add(field,"invalid_or_missing_list")
            return
        if word not in vals:
            add(field,"required_value_missing")
    required("response_types_supported","code",combined=True)
    try:
        subj=labels(d.get("subject_types_supported"))
        if not subj<= {"public","pairwise"}:
            add("subject_types_supported","invalid_subject_type")
    except ValueError:
        add("subject_types_supported","invalid_or_missing_list")
    if "grant_types_supported" in d:
        required("grant_types_supported","authorization_code")
    if p["require_pkce_s256"]:
        required("code_challenge_methods_supported","S256")
    field="id_token_signing_alg_values_supported"
    try:
        alg=labels(d.get(field))
        if any(v.lower()=="none" for v in alg):
            add(field,"unsigned_algorithm")
        if alg-approved:
            add(field,"algorithm_not_approved")
    except ValueError:
        add(field,"invalid_or_missing_list")
    return {"pass":not findings,"findings":findings,"metadata_sha256":hashlib.sha256(meta).hexdigest(),
            "policy_sha256":hashlib.sha256(rules).hexdigest(),"attribution":CREDIT}


def read(path):
    with Path(path).open("rb") as f:
        return f.read(CAP+1)


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("metadata")
    p.add_argument("policy")
    a=p.parse_args()
    try:
        result=audit(read(a.metadata),read(a.policy))
    except (ValueError,OSError,RecursionError) as e:
        p.exit(2,f"issuerpin: {e}\n")
    print(json.dumps(result,sort_keys=True,indent=2))
    return int(not result["pass"])


if __name__=="__main__":
    sys.exit(main())
