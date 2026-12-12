# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Verify checked-in SENTINEL archives against the current release catalogue."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
from urllib.parse import urlsplit
from zipfile import BadZipFile, ZipFile

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
REPOSITORY = "mitty93-lang/SENTINEL"
HEX = re.compile(r"[0-9a-f]{64}")
REF = re.compile(r"[0-9a-f]{40}")
DISCOVERY_LINK = re.compile(r"https://github\.com/mitty93-lang/SENTINEL/(?:blob|tree)/[^/\s)]+/releases/[^\s)]+")
ID = re.compile(r"SEN-[A-Z]+-[0-9]+")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
MANIFEST = re.compile(r"catalogue/manifest-v[0-9]+\.[0-9]+\.[0-9]+\.json")
FILE_CAP = 32 * 1024 * 1024
MEMBER_CAP = 16 * 1024 * 1024


def unique(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError("duplicate JSON key in release metadata")
        result[key] = value
    return result


def checked_file(root, name):
    parts = name.split("/")
    if not parts or any(not NAME.fullmatch(q) or q in (".", "..") for q in parts):
        raise ValueError(f"invalid repository path: {name}")
    p = root
    for part in parts:
        p = p / part
        if p.is_symlink():
            raise ValueError(f"symlink is not permitted: {name}")
    if not p.is_file():
        raise ValueError(f"missing file: {name}")
    return p


def read(path, limit=FILE_CAP):
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"file exceeds size limit: {path.name}")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def release_ref(url, action, relative):
    if not isinstance(url, str):
        raise ValueError("missing release URL")
    parser = urlsplit(url)
    prefix = f"/{REPOSITORY}/{action}/"
    if parser.scheme != "https" or parser.netloc != "github.com" or not parser.path.startswith(prefix) or parser.query or parser.fragment:
        raise ValueError("URL must identify a canonical SENTINEL artifact")
    ref, sep, rest = parser.path[len(prefix):].partition("/")
    if not REF.fullmatch(ref):
        raise ValueError("URL must pin an immutable release commit")
    if not sep or rest != relative:
        raise ValueError("release URL and expected path do not match")
    return ref


def verify_zip(root, entry):
    rid, version = entry.get("id"), entry.get("version")
    if not isinstance(rid, str) or not ID.fullmatch(rid) or not isinstance(version, str) or not VERSION.fullmatch(version):
        raise ValueError("invalid release ID or version")
    prefix = f"releases/{rid}/v{version}"
    zip_path = f"releases/{rid}/SENTINEL-{rid}-v{version}.zip"
    source_ref = release_ref(entry.get("source_url", entry.get("public_url")), "tree", prefix)
    package_ref = release_ref(entry.get("package_url"), "blob", zip_path)
    if source_ref != package_ref:
        raise ValueError(f"source and ZIP refs differ: {rid}")
    sha = entry.get("package_sha256")
    if not isinstance(sha,str) or not HEX.fullmatch(sha):
        raise ValueError(f"invalid package digest: {rid}")
    zfile = checked_file(root, zip_path)
    archive = read(zfile)
    if digest(archive) != sha:
        raise ValueError(f"ZIP digest mismatch: {rid}")
    checksum = read(checked_file(root, prefix + "/SHA256SUMS"), MEMBER_CAP)
    expected = {"SHA256SUMS": checksum}
    for line in checksum.decode("utf-8").splitlines():
        sig, sep, member = line.partition("  ")
        member = member.removeprefix("./")
        if not sep or not HEX.fullmatch(sig) or not NAME.fullmatch(member) or member in expected:
            raise ValueError(f"invalid checksum manifest: {rid}")
        content = read(checked_file(root, prefix + "/" + member), MEMBER_CAP)
        if digest(content) != sig:
            raise ValueError(f"source checksum mismatch: {rid}/{member}")
        expected[member] = content
    if not {"LICENSE","NOTICE","AUTHORS","TEST-RESULTS.txt"} <= expected.keys():
        raise ValueError(f"required evidence files missing: {rid}")
    if b"Adam Joseph Rivers" not in expected["AUTHORS"] or b"LicenseRef-NULLIFY-Attribution-1.0" not in expected["LICENSE"]:
        raise ValueError(f"release attribution missing: {rid}")
    import io
    with ZipFile(io.BytesIO(archive)) as z:
        members = z.infolist()
        if len(members) != len(expected) or {i.filename for i in members} != expected.keys():
            raise ValueError(f"ZIP contents differ from manifest: {rid}")
        for i in members:
            mode = i.external_attr >> 16
            if i.is_dir() or stat.S_ISLNK(mode) or i.file_size != len(expected[i.filename]):
                raise ValueError(f"ZIP member size or type mismatch: {rid}/{i.filename}")
            if z.read(i) != expected[i.filename]:
                raise ValueError(f"ZIP content mismatch: {rid}/{i.filename}")
    return len(expected), package_ref != "main"


def verify_discovery_links(root, documents, expected):
    count = 0
    for name in sorted(documents):
        body = read(checked_file(root, name), MEMBER_CAP).decode("utf-8")
        for url in DISCOVERY_LINK.findall(body):
            if url not in expected:
                raise ValueError(f"release link does not match catalogue: {name}: {url}")
            count += 1
    return count


def verify(root):
    cfg = json.loads(read(checked_file(root, "project/config.json")).decode("utf-8"),object_pairs_hook=unique)
    path = cfg["catalogue"]
    if not isinstance(path,str) or not MANIFEST.fullmatch(path):
        raise ValueError("invalid current catalogue path")
    catalogue = json.loads(read(checked_file(root,path)).decode("utf-8"),object_pairs_hook=unique)
    entries = catalogue["entries"]
    if not isinstance(entries,list) or not all(isinstance(e,dict) for e in entries):
        raise ValueError("expected a list of catalogue entries")
    seen=set()
    expected_links=set()
    count=total=pinned=0
    for release in entries:
        if release.get("state")!="published_verified":
            continue
        rid=release.get("id")
        if not isinstance(rid,str) or rid in seen:
            raise ValueError("invalid or duplicate published release ID")
        seen.add(rid)
        members,immutable=verify_zip(root,release)
        expected_links.update((release.get("source_url",release.get("public_url")),release["package_url"]))
        total+=members
        count+=1
        pinned+=immutable
    if not count:
        raise ValueError("no published releases to verify")
    return {"catalogue":path,"verified_zips":count,"verified_zip_members":total,
            "immutable_release_links":pinned,"branch_release_links":count-pinned,
            "verified_discovery_links":verify_discovery_links(root,{"README.md","llms.txt"},expected_links)}


def main():
    print(CREDIT,file=sys.stderr)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1])
    args=parser.parse_args()
    try:
        report=verify(args.root.resolve())
    except (OSError,ValueError,TypeError,KeyError,BadZipFile,RecursionError) as exc:
        print(f"release verification failed: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0


if __name__=="__main__":
    sys.exit(main())
