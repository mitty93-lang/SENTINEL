# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC
"""Audit locally exported TLS server certificates using explicit trust roots."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.x509.verification import PolicyBuilder, Store, VerificationError

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC — https://github.com/mitty93-lang/SENTINEL"
STAMP = "%Y-%m-%dT%H:%M:%SZ"
MAX_FILE = 1024 * 1024
MAX_CASES = 200
PATH_PART = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}")
DNS_LABEL = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?",re.ASCII)
PEM = re.compile(rb"-----BEGIN CERTIFICATE-----[\r\n]+[A-Za-z0-9+/=\r\n]+-----END CERTIFICATE-----")


def read(path):
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("input is not a regular non-symlink file")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0)
                 | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd,"rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("input is not a regular file")
        raw=stream.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:
        raise ValueError("file exceeds 1 MiB")
    return raw


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:
            raise ValueError("duplicate JSON key")
        d[k]=v
    return d


def fields(doc, names, optional=()):
    if type(doc) is not dict or not set(names)<=doc.keys() or set(doc)-set(names)-set(optional):
        raise ValueError("unexpected or missing record fields")


def timestamp(text):
    d=datetime.strptime(text,STAMP)
    if d.strftime(STAMP)!=text:
        raise ValueError("expected whole-second UTC YYYY-MM-DDTHH:MM:SSZ")
    return d.replace(tzinfo=timezone.utc)


def service(value):
    if type(value) is not str or value != value.strip() or "%" in value:
        raise ValueError("expected a DNS A-label name or an IP address")
    try:
        return x509.IPAddress(ipaddress.ip_address(value))
    except ValueError:
        pass
    if len(value)>253 or not all(DNS_LABEL.fullmatch(p) for p in value.split(".")) or value.split(".")[-1].isdigit():
        raise ValueError("expected a DNS A-label name or an IP address")
    return x509.DNSName(value.lower())


def named_path(root,text):
    if type(text) is not str or not all(PATH_PART.fullmatch(p) for p in text.split("/")):
        raise ValueError("use plain relative paths within the manifest folder")
    p=root
    for part in PurePosixPath(text).parts:
        p=p/part
        if p.is_symlink():
            raise ValueError("symlink in evidence path")
    if not p.resolve().is_relative_to(root):
        raise ValueError("evidence path leaves the manifest folder")
    return p


def certificates(raw,max_count):
    if raw.lstrip().startswith(b"-----BEGIN"):
        blocks=[]
        pos=0
        for match in PEM.finditer(raw):
            if raw[pos:match.start()].strip() or len(blocks)>=max_count:
                raise ValueError("malformed or oversized certificate-only PEM bundle")
            blocks.append(x509.load_pem_x509_certificate(match.group()))
            pos=match.end()
        if not blocks or raw[pos:].strip():
            raise ValueError("expected certificate-only PEM with no private key blocks")
        result=blocks
    else:
        result=[x509.load_der_x509_certificate(raw)]
    fingerprints=[cert.fingerprint(hashes.SHA256()) for cert in result]
    if len(set(fingerprints))!=len(result):
        raise ValueError("duplicate certificates in bundle")
    return result


def evaluate(manifest_file, at, renewal_days):
    stamp=timestamp(at)
    if not 0<=renewal_days<=730:
        raise ValueError("renewal threshold must be 0 to 730 days")
    raw=read(manifest_file)
    doc=json.loads(raw,object_pairs_hook=unique)
    fields(doc,("trust_roots","services"))
    if type(doc["services"]) is not list or not 1<=len(doc["services"])<=MAX_CASES:
        raise ValueError("expected 1 to 200 service rows")
    root=manifest_file.parent.resolve()
    cache={}
    byte_count=0
    cert_count=0
    def material(path, count):
        nonlocal byte_count, cert_count
        file=named_path(root,path)
        if file not in cache:
            if len(cache)>=250:
                raise ValueError("too many evidence files")
            data=read(file)
            byte_count+=len(data)
            if byte_count>32*MAX_FILE:
                raise ValueError("total evidence byte cap exceeded")
            parsed=certificates(data,count)
            cert_count+=len(parsed)
            if cert_count>1024:
                raise ValueError("total certificate cap exceeded")
            cache[file]=(parsed,hashlib.sha256(data).hexdigest())
        certs,digest=cache[file]
        if len(certs)>count or count==1 and len(certs)!=1:
            raise ValueError("unexpected number of certificates in supplied file")
        return certs,digest
    roots,root_sha=material(doc["trust_roots"],128)
    try:
        if not all(c.extensions.get_extension_for_class(x509.BasicConstraints).value.ca for c in roots):
            raise ValueError("trust bundle must contain CA certificates only")
    except x509.ExtensionNotFound as exc:
        raise ValueError("trust certificate lacks CA basic constraints") from exc
    policy=PolicyBuilder().store(Store(roots)).time(stamp).max_chain_depth(6)
    ids=set()
    entries=[]
    for record in doc["services"]:
        fields(record,("id","identity","leaf"),("intermediates",))
        name=record["id"]
        if type(name) is not str or not PATH_PART.fullmatch(name) or name in ids:
            raise ValueError("invalid or repeated service ID")
        ids.add(name)
        subject=service(record["identity"])
        leafs,leaf_sha=material(record["leaf"],1)
        if "intermediates" in record:
            intermediates, intermediate_sha=material(record["intermediates"],32)
        else:
            intermediates,intermediate_sha=[],None
        leaf=leafs[0]
        expires=leaf.not_valid_after_utc
        delta=int((expires-stamp).total_seconds())
        row={"id":name,"expected_identity":str(subject.value),"leaf_sha256":leaf.fingerprint(hashes.SHA256()).hex(),
             "leaf_input_sha256":leaf_sha,"intermediate_input_sha256":intermediate_sha,
             "valid_from":leaf.not_valid_before_utc.strftime(STAMP),"valid_until":expires.strftime(STAMP),
             "seconds_left":delta,"renewal_due":0<=delta<=renewal_days*86400}
        try:
            path=policy.build_server_verifier(subject).verify(leaf,intermediates)
            row.update(status="verified",trust_anchor_sha256=path[-1].fingerprint(hashes.SHA256()).hex(),chain_length=len(path))
        except VerificationError:
            row["status"]="not_yet_valid" if stamp<leaf.not_valid_before_utc else "expired" if delta<0 else "path_or_identity_failed"
        entries.append(row)
    entries.sort(key=lambda r:r["id"])
    return {"schema_version":1,"checked_at":at,"renewal_days":renewal_days,
            "trust_roots_sha256":root_sha,"manifest_sha256":hashlib.sha256(raw).hexdigest(),
            "services":entries,"totals":{"services":len(entries),
               "verified":sum(r["status"]=="verified" for r in entries),
               "needs_renewal":sum(r["status"]=="verified" and r["renewal_due"] for r in entries)}}


def main(argv=None):
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("--at",required=True)
    p.add_argument("--renewal-days",type=int,default=30)
    p.add_argument("--format",choices=("json","csv"),default="json")
    p.add_argument("--require-current",action="store_true")
    a=p.parse_args(argv)
    try:
        report=evaluate(a.manifest,a.at,a.renewal_days)
    except (OSError,ValueError,TypeError,RecursionError) as exc:
        p.exit(2,f"{exc}\n")
    if a.format=="json":
        print(json.dumps(report,sort_keys=True,indent=2))
    else:
        cols=("id","expected_identity","status","valid_from","valid_until","seconds_left","renewal_due",
              "leaf_sha256","leaf_input_sha256","intermediate_input_sha256","trust_anchor_sha256","chain_length",
              "checked_at","trust_roots_sha256","manifest_sha256")
        writer=csv.DictWriter(sys.stdout,fieldnames=cols,lineterminator="\n")
        writer.writeheader()
        for row in report["services"]:
            writer.writerow({k:(row|report).get(k) for k in cols})
    counts=report["totals"]
    return 3 if a.require_current and (counts["verified"]!=counts["services"] or counts["needs_renewal"]) else 0


if __name__=="__main__":
    raise SystemExit(main())
