# RadioPolicy v0.1.0

## About

RadioPolicy checks a saved hostapd configuration against a personal Wi-Fi policy before administrators deploy it. It reviews every access point section separately and shows which settings need attention. Reports identify sections by number and omit network names, passwords, key-file paths and source configuration contents.

**SEN-CY-09-03: Wireless configuration review**  
Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC.

## Quick start

Use Python 3.10+ from the extracted ZIP:

```sh
python tool.py example-hostapd.conf
python tool.py example-hostapd.conf --profile sae-transition --format csv
```

The default SAE-only profile marks the second example access point for review because it allows older personal clients and does not require management-frame protection. The explicit transition profile accepts the fixture. Supply the saved configuration you are authorized to review.

## Profiles and outputs

- **sae-only** requires explicit RSN-only settings, SAE or FT-SAE authentication, required management-frame protection, explicit CCMP/GCMP-family RSN ciphers, and WPS enrollment disabled.
- **sae-transition** permits the documented PSK family alongside SAE. It requires management-frame protection at least optional when PSK is present, and required for an SAE-only section.
- One `interface` and multiple `bss` sections are supported. Values are reviewed as explicitly declared per section. The reviewer does not follow include directives or infer device defaults. Reports use stable named findings and do not copy configuration values. This is an offline configuration-policy check, not a negotiated connection check.
- Exit 0 means no findings, 1 means a configuration needs review, 2 means invalid or unsupported input. Input limit: 1 MiB and 128 sections.

Configuration semantics: [hostapd documented settings](https://android.googlesource.com/platform/external/wpa_supplicant_8/%2B/master/hostapd/hostapd.conf). See [PROVENANCE](PROVENANCE.md) for the pinned upstream fixture used during verification. Run `python -m unittest -v` and `sha256sum -c SHA256SUMS`. The code uses the accompanying attribution-required license.
