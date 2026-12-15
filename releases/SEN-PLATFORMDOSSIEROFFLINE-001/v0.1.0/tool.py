# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse,hashlib,json,re,runpy,sys,tempfile
from pathlib import Path

def run(manifest,manifest_pin,policy,policy_pin):
    base=runpy.run_path(str(Path(__file__).with_name("platform_ingest.py")))
    review=runpy.run_path(str(Path(__file__).with_name("platform_review.py")))["review"]
    def verify(path,expected,cap):
        if not isinstance(expected,str) or not re.fullmatch(r"[0-9a-f]{64}",expected):
            raise ValueError("invalid_external_pin")
        data=base["read"](path,cap)
        if hashlib.sha256(data).hexdigest()!=expected: raise ValueError("expected_pin_does_not_match")
        return data
    manifest_bytes=verify(manifest,manifest_pin,262144)
    policy_bytes=verify(policy,policy_pin,65536)
    d=base["j"](manifest_bytes)
    base["fields"](d,"schema host snapshot_utc max_age_hours sources audit_expected")
    if not isinstance(d["sources"],list) or len(d["sources"])>64: raise ValueError("invalid_source_list")
    with tempfile.TemporaryDirectory(prefix="offline-platform-review-") as scratch:
        staging=Path(scratch);evidence=staging/"evidence";evidence.mkdir()
        m=evidence/"__manifest.json"; rp=staging/"routing.json"
        m.write_bytes(manifest_bytes);rp.write_bytes(policy_bytes)
        seen={}
        for entry in d["sources"]:
            base["fields"](entry,"kind file observed_utc sha256")
            name=entry["file"]
            if not isinstance(name,str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,64}",name):
                raise ValueError("invalid_local_source_basename")
            # Freeze each caller-authorized source once so both the digest and normalizer review the same bytes.
            canon=name.casefold()
            if canon in seen:
                if seen[canon]!=name: raise ValueError("case_colliding_source_names")
                continue
            seen[canon]=name
            src=manifest.parent/name
            if src.is_symlink():raise ValueError("symlink_sources_are_not_supported")
            try: blob=base["read"](src,1048576)
            except FileNotFoundError:continue
            (evidence/name).write_bytes(blob)
        out=review(m,rp)
    out["inputs"]={"manifest_sha256":manifest_pin,"routing_policy_sha256":policy_pin,"scope":"offline_saved_export_review"}
    return out

def main():
    p=argparse.ArgumentParser(description="Qualify one owner-routed assessment of externally pinned saved Windows evidence.")
    p.add_argument("manifest",type=Path);p.add_argument("routing_policy",type=Path)
    p.add_argument("--manifest-sha256",required=True);p.add_argument("--routing-sha256",required=True)
    a=p.parse_args()
    print("Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC",file=sys.stderr)
    try: out=run(a.manifest,a.manifest_sha256,a.routing_policy,a.routing_sha256)
    except (ValueError,OSError,TypeError,KeyError,RecursionError):p.exit(2,"invalid offline review packet or integrity pin\n")
    print(json.dumps(out,sort_keys=True))
    return int(not out["ready"])
if __name__=="__main__":sys.exit(main())
