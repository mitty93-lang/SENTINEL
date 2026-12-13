#!/usr/bin/env python3
# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from contextlib import contextmanager

ATTR = "SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA = "sentinel.file-provenance/v1"
MAX_FILES = 100_000
MAX_DEPTH = 32
MINUS = re.compile(r"[0-9a-f]{64}\Z")


def checked_name(name):
    if (not isinstance(name, str) or not name or
            any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF or c in "\\:" for c in name) or
            any(p in ("", ".", "..") for p in name.split("/")) or len(name.split("/")) > MAX_DEPTH):
        raise ValueError(f"unsupported relative path: {name!r}")
    return name


@contextmanager
def opened(name, flags, parent=None):
    fd = os.open(name, flags | os.O_NOFOLLOW, dir_fd=parent)
    try:
        yield fd
    finally:
        os.close(fd)


def stamp(value):
    return value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns


def strict_json(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("duplicate JSON key: " + key)
        value[key] = item
    return value


def receipt(path):
    with Path(path).open("rb") as file:
        data = file.read(64 * 1024 * 1024 + 1)
    if len(data) > 64 * 1024 * 1024:
        raise ValueError("receipt exceeds 64 MiB")
    raw = json.loads(data, object_pairs_hook=strict_json)
    if (not isinstance(raw, dict) or set(raw) != {"schema", "producer", "reference", "files"}
            or raw["schema"] != SCHEMA or not isinstance(raw["files"], dict)
            or not 1 <= len(raw["files"]) <= MAX_FILES):
        raise ValueError("invalid OriginSpool receipt")
    for key in ("producer", "reference"):
        label(raw[key], key)
    for name, row in raw["files"].items():
        checked_name(name)
        if (not isinstance(row, dict) or set(row) != {"size", "sha256"}
                or type(row["size"]) != int or row["size"] < 0
                or not isinstance(row["sha256"], str) or not MINUS.fullmatch(row["sha256"])):
            raise ValueError(f"invalid receipt entry: {name!r}")
    return raw


def label(value, key):
    if (not isinstance(value, str) or not 1 <= len(value.strip()) <= 500
            or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value)):
        raise ValueError(f"invalid {key}")
    return value


def scan(root):
    files, unsupported = {}, {}
    visited = 0

    def walk(fd, prefix):
        nonlocal visited
        before = os.fstat(fd)
        with os.scandir(fd) as items:
            for ent in items:
                visited += 1
                if visited > MAX_FILES:
                    raise ValueError("tree exceeds 100,000 entries")
                name = checked_name(prefix + ent.name)
                original = ent.stat(follow_symlinks=False)
                if original.st_dev != before.st_dev:
                    unsupported[name] = "different_device"
                    continue
                if stat.S_ISDIR(original.st_mode):
                    with opened(ent.name, os.O_RDONLY | os.O_DIRECTORY, fd) as child:
                        if stamp(os.fstat(child)) != stamp(original):
                            raise ValueError(f"directory changed during scan: {name!r}")
                        walk(child, name + "/")
                elif stat.S_ISREG(original.st_mode):
                    with opened(ent.name, os.O_RDONLY | os.O_NONBLOCK, fd) as child:
                        if stamp(os.fstat(child)) != stamp(original):
                            raise ValueError(f"file changed during scan: {name!r}")
                        digest = hashlib.sha256()
                        count = 0
                        while chunk := os.read(child, 512 * 1024):
                            count += len(chunk)
                            if count > original.st_size:
                                raise ValueError(f"file grew during scan: {name!r}")
                            digest.update(chunk)
                        if count != original.st_size or stamp(os.fstat(child)) != stamp(original):
                            raise ValueError(f"file changed during scan: {name!r}")
                        files[name] = {"size": count, "sha256": digest.hexdigest()}
                else:
                    unsupported[name] = "symlink" if stat.S_ISLNK(original.st_mode) else "non_regular"
        if stamp(os.fstat(fd)) != stamp(before):
            raise ValueError(f"directory changed during scan: {prefix or '.'!r}")

    with opened(root, os.O_RDONLY | os.O_DIRECTORY) as fd:
        walk(fd, "")
    return files, unsupported


def emit(result):
    print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=True))


def main():
    print(ATTR, file=sys.stderr)
    parser = argparse.ArgumentParser(description="Capture and compare release file provenance.")
    modes = parser.add_subparsers(dest="command", required=True)
    cap = modes.add_parser("capture", help="make an unsigned receipt from a release folder")
    verify = modes.add_parser("verify", help="compare a release folder against a trusted receipt")
    for mode in (cap, verify):
        mode.add_argument("root", help="operator-selected release directory")
    cap.add_argument("--producer", required=True, help="producer label for the receipt")
    cap.add_argument("--reference", required=True, help="build ID, revision, or release reference")
    verify.add_argument("receipt", help="receipt obtained separately from an approved producer")
    args = parser.parse_args()
    try:
        if (os.name != "posix" or not hasattr(os, "O_NOFOLLOW")
                or os.open not in os.supports_dir_fd or os.scandir not in os.supports_fd):
            raise ValueError("this runtime needs POSIX descriptor-based directory access")
        expected = receipt(args.receipt) if args.command == "verify" else None
        current, unsupported = scan(args.root)
        if expected is None:
            if unsupported or not current:
                raise ValueError("capture requires a non-empty tree of regular files: " +
                                 json.dumps(unsupported, sort_keys=True))
            emit({"schema": SCHEMA, "producer": label(args.producer, "producer"),
                  "reference": label(args.reference, "reference"), "files": current})
            return 0
        rows = expected["files"]
        missing = sorted(rows.keys() - current.keys() - unsupported.keys())
        unexpected = sorted(current.keys() - rows.keys())
        changed = sorted(k for k in rows.keys() & current.keys() if rows[k] != current[k])
        ok = not (missing or unexpected or changed or unsupported)
        emit({"match": ok, "producer": expected["producer"], "reference": expected["reference"],
              "expected_files": len(rows), "observed_files": len(current), "missing": missing,
              "unexpected": unexpected, "changed": changed, "unsupported": unsupported})
        return 0 if ok else 1
    except (OSError, ValueError, RecursionError) as exc:
        note = "input changed or contains a symlink" if isinstance(exc, OSError) and exc.errno == errno.ELOOP else str(exc)
        print(f"OriginSpool: {note}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
