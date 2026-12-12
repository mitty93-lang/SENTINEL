# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Verify declared S3 controls in a local CloudFormation JSON template."""
import argparse
import json
from pathlib import Path
import re
import sys

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
FLAGS=("BlockPublicAcls","BlockPublicPolicy","IgnorePublicAcls","RestrictPublicBuckets")
ALGORITHMS=("AES256","aws:kms","aws:kms:dsse")
LOGICAL=re.compile(r"[A-Za-z][A-Za-z0-9]{0,254}")


def unique(pairs):
    result={}
    for key,value in pairs:
        if key in result:
            raise ValueError("duplicate JSON property")
        result[key]=value
    return result


def evaluate(template):
    if not isinstance(template,dict) or not isinstance(template.get("Resources"),dict):
        raise ValueError("expected a CloudFormation Resources object")
    output=[]
    for rid,rec in sorted(template["Resources"].items()):
        if not LOGICAL.fullmatch(rid) or not isinstance(rec,dict) or not isinstance(rec.get("Type"),str):
            raise ValueError("invalid resource entry")
        if rec["Type"]!="AWS::S3::Bucket":
            continue
        props=rec.get("Properties",{})
        if not isinstance(props,dict):
            raise ValueError("bucket Properties must be an object")
        bap=props.get("PublicAccessBlockConfiguration")
        enc=props.get("BucketEncryption")
        encs=enc.get("ServerSideEncryptionConfiguration") if isinstance(enc,dict) else None
        version=props.get("VersioningConfiguration")
        def rule_ok(row):
            rule=row.get("ServerSideEncryptionByDefault") if isinstance(row,dict) else None
            return isinstance(rule,dict) and rule.get("SSEAlgorithm") in ALGORITHMS
        checks={
            "explicit_public_access_block": isinstance(bap,dict) and all(bap.get(flag) is True for flag in FLAGS),
            "explicit_default_encryption": isinstance(encs,list) and bool(encs) and all(map(rule_ok,encs)),
            "explicit_versioning_enabled": isinstance(version,dict) and version.get("Status")=="Enabled",
        }
        output.append(dict(logical_id=rid,checks=checks,passed=all(checks.values())))
    if not output:
        raise ValueError("template does not declare any S3 buckets")
    return dict(schema="sentinel.cloudformation-s3-controls.v1",buckets=output,passed=all(x["passed"] for x in output))


def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("template",type=Path)
    path=p.parse_args().template
    try:
        if not path.is_file():
            raise ValueError("template must be a regular file")
        cap=4*1024*1024
        with path.open("rb") as f:
            raw=f.read(cap+1)
        if len(raw)>cap:
            raise ValueError("template exceeds 4 MiB")
        result=evaluate(json.loads(raw.decode("utf-8-sig"),object_pairs_hook=unique))
    except (OSError,ValueError,RecursionError) as exc:
        print(f"template rejected: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0 if result["passed"] else 1


if __name__=="__main__":
    sys.exit(main())
