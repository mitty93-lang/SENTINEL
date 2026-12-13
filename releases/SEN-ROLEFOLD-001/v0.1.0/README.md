# RoleFold 0.1.0

A role can pick up permission from another role without listing it directly. RoleFold compares the full inherited permission set with the role owner's approved list. It flags excess and missing permissions and pairs that should never belong to one role. Teams can use it before approving an updated identity export.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. Catalogue SEN-CY-10-02 Role review.

```sh
python tool.py example.json > role-review.json
```

Try it with Python 3.10 or newer; there are no runtime dependencies. The example shows an approval role inheriting writing permissions, violating the example separation-of-duties pair. Changing the reviewer to inherit only the reader removes the issue.

Copy the example's exact JSON keys. Use one row per role. `inherits` identifies parent roles whose permissions this role receives. `direct` lists permissions recorded on the role itself. `allow` and `require` must come from an owner-approved policy, not from a copy of the observed grants; required values must also appear in allow. Each `conflicts` entry is a pair of permissions forbidden together. IDs are local lowercase tokens; see example. Cycles, unknown parents and role duplicates are rejected.

Exit 0 passes local comparison, exit 1 means review findings, and exit 2 means the record was not comparable or readable. Output lists excess permission and its contributing role, missing required permissions, conflicting pairs, and the input SHA-256. Direct origin wins; otherwise the first contributing parent in alphabetical order supplies the reported origin. The output is a read-only review of the export, not enforcement or verification of a live identity system. It implements positive grants and inheritance, not runtime conditions, explicit denies, effective user membership, or context-dependent rules. Limit: 2,000 roles, up to 32 parents and 512 effective grants per role, 128 conflict pairs, and 8 MiB input.

Reference: [NIST role-based access control](https://csrc.nist.gov/projects/role-based-access-control/faqs).
