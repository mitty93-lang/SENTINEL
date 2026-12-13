# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from hashlib import sha256
TOOL=Path(__file__).resolve().with_name("tool.py")
MEDIA="application/json"; BASE=dict(operation_id="listCards",method="get",status="200",media=MEDIA,require_schema=True)
RESPONSE={"description":"Published cards","content":{MEDIA:{"schema":{"type":"array"}}}}
SPEC={"openapi":"3.1.2","paths":{"/cards":{"get":{"operationId":"listCards","responses":{"200":RESPONSE}}}}}
class CLI(unittest.TestCase):
    def run_cli(self,spec=SPEC,rows=(BASE,),raw=None):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); a=p/"api.json"; b=p/"policy.json"
            a.write_text(raw if raw is not None else json.dumps(spec))
            b.write_text(json.dumps(dict(schema=1,checks=rows)))
            got=subprocess.run([sys.executable,"-B",str(TOOL),str(a),str(b)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",got.stderr)
            r=json.loads(got.stdout) if got.stdout else None
            if r:
                self.assertEqual(r.pop("spec_sha256"),sha256(a.read_bytes()).hexdigest())
                self.assertEqual(r.pop("policy_sha256"),sha256(b.read_bytes()).hexdigest())
            return got.returncode,r
    def changed(self,response):
        spec=copy.deepcopy(SPEC); spec["paths"]["/cards"]["get"]["responses"]["200"]=response; return spec
    def issues(self,*args,**kw):
        rc,r=self.run_cli(*args,**kw); self.assertEqual(rc,1); return r["checks"][0]["issues"]
    def test_pass(self):
        rc,r=self.run_cli(); self.assertEqual((rc,r["passed"]),(0,1))
    def test_method(self):
        self.assertEqual(self.issues(rows=(dict(BASE,method="post"),)),["method-mismatch"])
    def test_status_is_exact(self):
        with_default=copy.deepcopy(SPEC); with_default["paths"]["/cards"]["get"]["responses"]["default"]=RESPONSE
        self.assertEqual(self.issues(with_default,(dict(BASE,status="201"),)),["missing-exact-status"])
    def test_media_is_exact(self):
        self.assertEqual(self.issues(rows=(dict(BASE,media="text/plain"),)),["missing-exact-media"])
    def test_missing_schema_and_description(self):
        self.assertEqual(self.issues(self.changed({"description":"  ","content":{MEDIA:{}}})),["missing-description","missing-schema"])
    def test_pass_component(self):
        s=self.changed({"$ref":"#/components/responses/Good"})
        s["components"]={"responses":{"Good":{"description":"Valid description","content":{MEDIA:{"schema":{"$ref":"#/components/schemas/Card"}}}}},"schemas":{"Card":{"type":"object"}}}
        rc,r=self.run_cli(s); self.assertEqual((rc,r["passed"]),(0,1))
    def test_external_reference_not_resolved(self):
        self.assertEqual(self.issues(self.changed({"$ref":"https://example.invalid/response"})),["response-unsupported-reference"])
    def test_reference_cycle(self):
        s=self.changed({"$ref":"#/components/responses/Loop"})
        s["components"]={"responses":{"Loop":{"$ref":"#/components/responses/Loop"}}}
        self.assertEqual(self.issues(s),["response-reference-cycle"])
    def test_missing_schema_ref(self):
        self.assertEqual(self.issues(self.changed({"description":"Card","content":{MEDIA:{"schema":{"$ref":"#/components/schemas/Absent"}}}})),["schema-missing-reference"])
    def test_duplicate_check(self):
        self.assertEqual(self.run_cli(rows=(BASE,BASE)),(2,None))
    def test_duplicate_json_member(self):
        self.assertEqual(self.run_cli(raw='{"openapi":"3.1.2","openapi":"3.0.0"}'),(2,None))
    def test_scale(self):
        count=10000
        s={"openapi":"3.0.3","paths":{f"/v{i}":{"get":{"operationId":f"op{i}","responses":{"200":RESPONSE}}} for i in range(count)}}
        rc,r=self.run_cli(s,tuple(dict(BASE,operation_id=f"op{i}") for i in range(count)))
        self.assertEqual((rc,r["passed"]),(0,count))
