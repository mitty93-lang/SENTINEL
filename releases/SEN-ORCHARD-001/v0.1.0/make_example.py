# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Generate a fictional metadata-only IPA for OrchardScope."""
import argparse
import plistlib
import sys
from zipfile import ZipFile,ZipInfo
from tool import CREDIT

APP={"CFBundleIdentifier":"org.example.orchard","CFBundleShortVersionString":"1.2.0",
     "CFBundleVersion":"12","MinimumOSVersion":"17.0","CFBundleSupportedPlatforms":["iPhoneOS"],
     "NSCameraUsageDescription":"Fictional fixture disclosure."}
EXT={**APP,"CFBundleIdentifier":"org.example.orchard.share"}


def example(path):
    with ZipFile(path,"x") as z:
        for name,data,fmt in (("Payload/Orchard.app/Info.plist",APP,plistlib.FMT_BINARY),
             ("Payload/Orchard.app/PlugIns/Share.appex/Info.plist",EXT,plistlib.FMT_XML)):
            z.writestr(ZipInfo(name,(2026,12,13,0,0,0)),plistlib.dumps(data,fmt=fmt))


if __name__=="__main__":
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("output")
    example(p.parse_args().output)
