# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
CORE=dict(backup_retention_period=7,storage_encrypted=True,deletion_protection=True)
def sample(actions=("update",),after=CORE,unknown=None,sensitive=None,typ="aws_db_instance",mode="managed"):
    return dict(type=typ,mode=mode,address="private-fixture-address",
        change=dict(actions=list(actions),after=after,after_unknown=unknown or {},after_sensitive=sensitive or {}))
class CLI(unittest.TestCase):
    def run_rows(self,*rows,minimum=7,version="1.2",raw=None):
        packet=dict(format_version=version,resource_changes=rows)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"plan.json"; f.write_text(raw if raw is not None else json.dumps(packet))
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f),"--min-backup-days",str(minimum)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            self.assertNotIn("private-fixture-address",p.stdout+p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("plan_sha256"),sha256(f.read_bytes()).hexdigest())
            return p.returncode,r
    def findings(self,*rows,**kw):
        rc,r=self.run_rows(*rows,**kw); self.assertEqual(rc,1); return r["records"][0]["findings"]
    def test_pass_boundary(self):
        rc,r=self.run_rows(sample()); self.assertEqual((rc,r["examined"],r["needs_review"]),(0,1,0))
    def test_exact_min(self):
        self.assertEqual(self.findings(sample(),minimum=8),["backup_retention_period:below-minimum"])
    def test_disabled_controls(self):
        self.assertEqual(self.findings(sample(after=dict(CORE,storage_encrypted=False,deletion_protection=False))),["storage_encrypted:disabled","deletion_protection:disabled"])
    def test_unknown_precedes_value(self):
        self.assertEqual(self.findings(sample(unknown={"storage_encrypted":True})),["storage_encrypted:unknown"])
    def test_sensitive_avoided(self):
        self.assertEqual(self.findings(sample(sensitive={"storage_encrypted":True})),["storage_encrypted:sensitive"])
    def test_missing_and_bad_type(self):
        self.assertEqual(self.findings(sample(after={"backup_retention_period":True,"storage_encrypted":True})),["backup_retention_period:invalid","deletion_protection:missing"])
    def test_delete(self):
        self.assertEqual(self.findings(sample(actions=["delete"],after=None)),["deletion"])
    def test_replace(self):
        self.assertEqual(self.findings(sample(actions=["create","delete"])),["replacement"])
    def test_not_managed_no_coverage(self):
        rc,r=self.run_rows(sample(mode="data"),sample(typ="aws_s3_bucket"))
        self.assertEqual((rc,r["coverage"],r["examined"]),(1,"no-managed-rds-declarations",0))
    def test_invalid_actions(self):
        self.assertEqual(self.run_rows(sample(actions=["create","update"])),(2,None))
    def test_invalid_version(self):
        self.assertEqual(self.run_rows(sample(),version="2.0"),(2,None))
    def test_large_cluster(self):
        rc,r=self.run_rows(*(sample(typ="aws_rds_cluster") for _ in range(10000)))
        self.assertEqual((rc,r["examined"]),(0,10000))
