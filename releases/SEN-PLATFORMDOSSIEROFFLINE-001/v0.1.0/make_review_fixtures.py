from pathlib import Path
import hashlib,json
p=Path("review-fixture");p.mkdir(exist_ok=False)
fixture={
 "secureboot":("boot.txt",b"True\r\n"),
 "deviceguard":("guard.json",b'{"VirtualizationBasedSecurityStatus":2,"SecurityServicesConfigured":[2],"SecurityServicesRunning":[2]}\n'),
 "bitlocker":("volume.json",b'{"volumes":[{"id":"system-volume","VolumeStatus":"FullyEncrypted","ProtectionStatus":"On","EncryptionPercentage":100},{"id":"work-volume","VolumeStatus":"FullyEncrypted","ProtectionStatus":"On","EncryptionPercentage":100}]}\n'),
 "audit":("audit.csv",b"Machine Name,Policy Target,Subcategory,Subcategory GUID,Inclusion Setting,Exclusion Setting,Setting Value\r\nsynthetic-machine,System,Security State Change,{0cce9210-69ae-11d9-bed3-505054503030},Success,,1\r\n")}
m=dict(schema=1,host="example-device",snapshot_utc="2026-12-15T18:00:00Z",max_age_hours=24,sources=[],audit_expected=[dict(id="security-state-change",guid="0cce9210-69ae-11d9-bed3-505054503030",code=1)])
for k,(name,raw) in fixture.items():
 (p/name).write_bytes(raw); m["sources"].append(dict(kind=k,file=name,observed_utc="2026-12-15T17:00:00Z",sha256=hashlib.sha256(raw).hexdigest()))
(p/"manifest.json").write_text(json.dumps(m,indent=2))
(p/"routing.json").write_text(json.dumps(dict(schema=1,host=m["host"],owners={k:"review-"+k for k in fixture},applicability={k:"required" for k in fixture},required_volumes=["system-volume","work-volume"]),indent=2))
