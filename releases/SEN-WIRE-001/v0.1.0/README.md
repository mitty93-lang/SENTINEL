# SENTINEL Offline Traffic Policy Gate v0.1.0

SEN-WIRE-001: Compare metadata from an authorized network export with declared internal networks and permitted egress protocols. Output counts by direction and protocol, plus counts of egress violations. The report omits source and destination addresses; the tool sends no network requests and never opens packet payloads.

Requires Python 3.10+. Export flow records to UTF-8 CSV with headers `src_ip,dst_ip,protocol`. Order does not matter. Other columns are ignored. Use text protocol labels tcp, udp, icmp, or icmpv6. Specify IPv4 and IPv6 boundaries in the JSON policy as CIDRs. The gate evaluates only matching IP families and counts rows, not unique connections or packets. It rejects empty evidence and does not treat overlapping or NAT-altered observations as a reconstruction of routing.

```
python tool.py flows.csv policy.json
python -m unittest -v
python package.py
```

Exit 0: no disallowed egress. Exit 1: one or more disallowed records. Exit 2: invalid input. The six-record example deliberately produces one UDP egress violation. This gate is an offline evidence check for a declared policy; it does not alter network access or determine whether other traffic existed.

Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC. Engineering assistance: Clueweld (ChatGPT).
