# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Validate recorded traffic metadata against a declared network policy."""
import argparse
import csv
import io
import ipaddress
import json
from pathlib import Path
import sys
from collections import Counter

CREDIT = "Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
FIELDS = ("src_ip", "dst_ip", "protocol")
PROTOCOLS = {"tcp", "udp", "icmp", "icmpv6"}
LIMIT = 8 * 1024 * 1024


def read(path, limit=LIMIT):
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("input exceeds permitted bytes")
    return data.decode("utf-8-sig")


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON policy key")
        result[key] = value
    return result


def evaluate(policy, text):
    if not isinstance(policy, dict) or set(policy) != {"internal_networks", "allowed_egress_protocols"}:
        raise ValueError("invalid policy shape")
    nets, allowed = policy["internal_networks"], policy["allowed_egress_protocols"]
    if not isinstance(nets, list) or not 1 <= len(nets) <= 128 or any(not isinstance(n,str) for n in nets):
        raise ValueError("policy requires 1–128 CIDR networks")
    if not isinstance(allowed, list) or any(not isinstance(v, str) or v not in PROTOCOLS for v in allowed):
        raise ValueError("invalid permitted protocol")
    by_version = {4: [], 6: []}
    for cidr in nets:
        net = ipaddress.ip_network(cidr, strict=True)
        if net.prefixlen == 0:
            raise ValueError("default routes are not internal boundaries")
        by_version[net.version].append(net)
    permitted = set(allowed)
    rows = csv.reader(io.StringIO(text, newline=""), strict=True)
    header = next(rows, None)
    if not header or len(set(header)) != len(header) or not set(FIELDS).issubset(header):
        raise ValueError("required CSV columns: src_ip,dst_ip,protocol")
    cols = [header.index(f) for f in FIELDS]
    directions = Counter()
    rates = Counter()
    violations = Counter()
    total = 0
    for row in rows:
        if len(row) != len(header):
            raise ValueError(f"wrong column count on CSV line {rows.line_num}")
        source, dest, proto = (row[i].strip() for i in cols)
        try:
            if "%" in source or "%" in dest:
                raise ValueError()
            a, b = ipaddress.ip_address(source), ipaddress.ip_address(dest)
            proto = proto.lower()
            if a.version != b.version or proto not in PROTOCOLS or (proto == "icmp" and a.version != 4) or (proto == "icmpv6" and a.version != 6):
                raise ValueError()
        except ValueError:
            raise ValueError(f"invalid address or protocol on CSV line {rows.line_num}") from None
        sa = any(a in net for net in by_version[a.version])
        sb = any(b in net for net in by_version[b.version])
        direction = {(True,True):"internal",(True,False):"egress",(False,True):"ingress",(False,False):"external"}[sa,sb]
        directions[direction] += 1
        rates[proto] += 1
        total += 1
        if direction == "egress" and proto not in permitted:
            violations[proto] += 1
    if not total:
        raise ValueError("traffic evidence contains no records")
    return dict(schema="sentinel.traffic-evidence.v1", records=total, directions=dict(directions),
                protocols=dict(rates), egress_policy_violations=dict(violations), passed=not violations)


def main():
    print(CREDIT, file=sys.stderr)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("flows", type=Path)
    cli.add_argument("policy", type=Path)
    args = cli.parse_args()
    try:
        report = evaluate(json.loads(read(args.policy, 65536), object_pairs_hook=unique), read(args.flows))
    except (OSError, ValueError, TypeError, csv.Error, RecursionError) as exc:
        print(f"evidence rejected: {exc}",file=sys.stderr)
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
