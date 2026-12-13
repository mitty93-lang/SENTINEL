# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,pathlib,subprocess,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def setUp(self):
        self.d=json.loads((ROOT/"example.json").read_text())
    def cli(self,code=0,raw=None):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d)/"p";p.write_bytes(json.dumps(self.d).encode() if raw is None else raw)
            r=subprocess.run([sys.executable,str(ROOT/"tool.py"),str(p)],capture_output=True,timeout=10)
        self.assertEqual(r.returncode,code,r.stderr);self.assertIn(b"Adam Joseph Rivers",r.stderr);self.assertNotIn(b"Traceback",r.stderr)
        if code==2:self.assertEqual(r.stdout,b"");return
        j=json.loads(r.stdout);self.assertEqual(len(j["input_sha256"]),64);return j
    def issue(self):
        return self.cli(1)["findings"][0]["code"]
    def test_clean_graph(self):
        self.assertEqual(self.cli()["reachable_components"],3)
    def test_dependency_upgrade_from_transitive_to_direct(self):
        self.d["edges"].append(["document-viewer","formatter"])
        self.assertEqual(self.issue(),"approval_mode_mismatch")
    def test_either_mode(self):
        self.d["edges"].append(["document-viewer","formatter"])
        self.d["approvals"][1]["mode"]="either";self.cli()
    def test_missing_approval(self):
        self.d["approvals"].pop()
        self.assertEqual(self.issue(),"approval_missing")
    def test_disconnected_component(self):
        self.d["nodes"].append("extra")
        self.assertEqual(self.issue(),"unreachable_component")
    def test_missing_node_reports_declared_child(self):
        self.d["edges"].append(["formatter","unknown"])
        self.assertEqual(self.cli(1)["findings"][0]["node"],"unknown")
    def test_cycle_and_downstream(self):
        self.d["edges"].append(["reader","reader"])
        j=self.cli(1)
        self.assertEqual({f["node"] for f in j["findings"] if f["code"]=="cycle_or_downstream_of_cycle"},{"formatter","reader"})
    def test_graph_parent_must_exist(self):
        self.d["edges"].append(["missing-parent","formatter"]);self.cli(2)
    def test_duplicate_graph_edge_and_id(self):
        e=self.d["edges"];e.append(e[0]);self.cli(2);e.pop()
        self.d["nodes"].append("reader");self.cli(2)
    def test_bad_receipt_and_json_duplicates(self):
        self.d["approvals"][0]["receipt"]="invalid.example";self.cli(2)
        self.cli(2,b'{"schema":1,"schema":1}')
    def test_unused_approval_does_not_create_node(self):
        self.d["approvals"].append(dict(node="not-used",mode="either",receipt="xx"));self.cli()
    def test_20000_node_chain(self):
        ids=[f"c-{i}" for i in range(20000)]
        self.d.update(root=ids[0],nodes=ids,edges=list(zip(ids,ids[1:])),
                      approvals=[dict(node=n,mode="either",receipt="local") for n in ids[1:]])
        self.assertEqual(self.cli()["reachable_components"],20000)
