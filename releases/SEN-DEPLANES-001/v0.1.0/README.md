# DepLanes 0.1.0

**Find missing, unreachable, or unapproved libraries in a saved release graph.** DepLanes checks the dependency declarations your release process already exported. It distinguishes libraries named directly by the release from indirect dependencies and flags when an indirect-only approval no longer fits.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-07-03, Dependency inspection.

```sh
python tool.py example.json > dependency-review.json
```

Use Python 3.10+ and the exact sample shape. Use stable, opaque aliases for pinned component identities, a single release root, unique node aliases, parent-to-child edge pairs, and one canonical approval per component. Approved mode may be direct, transitive or either. A node is direct only if the root has a link to it; all other reachable nodes are transitive. A component both directly and indirectly declared is direct. A graph-cycle finding can identify a cycle member or a component downstream from one, not proof that each listed component is itself circular. This check treats cycles as review findings, not as proof of a security defect.

Exit 0 means the supplied declarations match; 1 supplies findings; 2 rejects malformed input. No binary reading, package resolution, install, probing or assessment of vulnerabilities. The report contains the packet SHA-256, supplied aliases for findings, approval receipt IDs and counts. Keep the graph export and approvals independently verified. Up to 20,000 nodes, 50,000 edges and 8 MiB per packet.
