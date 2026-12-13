# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
"""Review permission changes between final text Android manifests."""
import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ATTR = "SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
ANDROID = "{http://schemas.android.com/apk/res/android}"
NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
MAX_API = 2147483647
MAX_BYTES = 8 * 1024 * 1024

def api(value):
    if not re.fullmatch(r"[1-9][0-9]{0,9}", value) or int(value) > MAX_API:
        raise ValueError(f"invalid numeric Android API level: {value!r}")
    return int(value)

def merge(ranges):
    out = []
    for lo, hi in sorted(ranges):
        if out and lo <= out[-1][1] + 1:
            old_lo, old_hi = out[-1]
            out[-1] = (old_lo, max(old_hi, hi))
        else:
            out.append((lo, hi))
    return out

def manifest(path, low, high):
    if not path.is_file():
        raise ValueError("manifest must be a regular file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("manifest exceeds 8 MiB")
    xml = raw.decode("utf-8-sig")
    if "\x00" in xml or re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", xml, re.I):
        raise ValueError("DTD, entity and non-UTF-8 input are not supported")
    root = ET.fromstring(xml)
    package = root.get("package", "")
    if root.tag != "manifest" or not NAME.fullmatch(package):
        raise ValueError("expected final Android manifest with a literal package name")
    mins = root.findall("uses-sdk")
    if len(mins) > 1:
        raise ValueError("multiple uses-sdk elements")
    if mins:
        low = max(low, api(mins[0].get(ANDROID + "minSdkVersion", "1")))
    ranges = {}
    for node in root:
        if node.tag not in {"uses-permission", "uses-permission-sdk-23", "uses-permission-sdk-m"}:
            continue
        name = node.get(ANDROID + "name", "")
        if not NAME.fullmatch(name):
            raise ValueError(f"invalid or unresolved permission name: {name!r}")
        lo = max(low, 23 if node.tag != "uses-permission" else 1)
        hi = min(high, api(node.get(ANDROID + "maxSdkVersion", str(MAX_API))))
        if lo <= hi:
            ranges.setdefault(name, []).append((lo, hi))
    return package, {k: merge(v) for k, v in ranges.items()}

def difference(left, right):
    out = []
    for lo, hi in left:
        pos = lo
        for start, end in right:
            if start > hi:
                break
            if end < pos:
                continue
            if start > pos:
                out.append((pos, start - 1))
            pos = max(pos, end + 1)
            if pos > hi:
                break
        if pos <= hi:
            out.append((pos, hi))
    return out

def review(before, after, low, high, allowed):
    first_package, old = manifest(before, low, high)
    package, new = manifest(after, low, high)
    if first_package != package:
        raise ValueError("package identities differ")
    permissions = []
    for name in sorted(set(old) | set(new)):
        a, b = old.get(name, []), new.get(name, [])
        add, drop = difference(b, a), difference(a, b)
        if add or drop:
            permissions.append(dict(name=name, before=a, after=b, newly_requested=add,
                                    no_longer_requested=drop, approval_required=bool(add) and name not in allowed))
    return dict(schema_version=1, package=package, api_window=[low, high],
                changes=permissions, requires_approval=sum(x["approval_required"] for x in permissions))

def main(argv=None):
    print(ATTR, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--min-api", type=api, default=1)
    p.add_argument("--max-api", type=api, default=MAX_API)
    p.add_argument("--allow", action="append", default=[], help="reviewed name approved for the selected API window")
    p.add_argument("--fail-on-unapproved", action="store_true")
    c = p.parse_args(argv)
    try:
        if c.min_api > c.max_api or any(not NAME.fullmatch(n) for n in c.allow):
            raise ValueError("invalid API window or approved permission name")
        result = review(c.before, c.after, c.min_api, c.max_api, set(c.allow))
    except (ValueError, ET.ParseError, OSError) as e:
        print(f"GrantWeave: {str(e)!r}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 1 if c.fail_on_unapproved and result["requires_approval"] else 0

if __name__ == "__main__":
    sys.exit(main())
