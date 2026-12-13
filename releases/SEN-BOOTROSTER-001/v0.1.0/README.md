# BootRoster 0.1.0

**Review saved boot order without touching firmware.** BootRoster checks whether the approved local option is first among enabled choices, flags other enabled options outside the approved local list, and checks one-time boot intent and declared Secure Boot status. Use it to review inventory snapshots before approving routine configuration changes.

Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC. SENTINEL SEN-CY-12-02, Boot configuration assessment.

```sh
python tool.py example.json > boot-review.json
```

Use Python 3.10+ and the sample's exact JSON fields. Define one primary and optional approved local recovery aliases. Export each system's configured option aliases and observed enabled state, normal order, one-time next option or null, and declared Secure Boot state. An enabled but unlisted option is still checked. Only approved, enabled local options can be next. No paths, firmware bytes, commands or addresses are accepted. The sample passes even though a disabled network option appears first in the saved order.

Exit 0 means the declared state matches; 1 returns findings; 2 rejects invalid inputs. Include only trusted normalized exports. This does not read or modify boot variables, validate UEFI signatures, prove firmware integrity, or predict a device's actual fallback behavior. Options as declared for the chosen operating profile do not stand in for measurements. Limits: 2,000 systems, 128 options each and 8 MiB total.

Terminology: [UEFI specifications, Boot Manager](https://uefi.org/specifications).
