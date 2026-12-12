# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
# SENTINEL | Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from tool import assert_paths,capture,relative,restore
BASE=Path(__file__).resolve().parent


class Kit(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.d=Path(t.name)
        self.snapshot=self.d/"snap";self.output=self.d/"kit"

    def capture(self):
        return capture(BASE,BASE/"example-plan.json",self.snapshot)

    def test_restore_exact_bytes(self):
        info=self.capture()
        self.assertEqual(info,restore(self.snapshot,self.output,info["lock_sha256"]))
        for n in ("example-facilitator.txt","example-worksheet.csv"):
            self.assertEqual((BASE/n).read_bytes(),(self.output/n).read_bytes())

    def test_deterministic_snapshot(self):
        info=self.capture(); other=self.d/"second"
        self.assertEqual(info,capture(BASE,BASE/"example-plan.json",other))
        self.assertEqual((self.snapshot/"kit-lock.json").read_bytes(),(other/"kit-lock.json").read_bytes())

    def test_tampered_material_rejected_before_output(self):
        lock=self.capture()["lock_sha256"]
        member=next((self.snapshot/"objects").iterdir())
        b=member.read_bytes();member.write_bytes(b"Z"+b[1:])
        with self.assertRaisesRegex(ValueError,"digest"):restore(self.snapshot,self.output,lock)
        self.assertFalse(self.output.exists())

    def test_wrong_lock_pin(self):
        self.capture()
        with self.assertRaisesRegex(ValueError,"pinned"):restore(self.snapshot,self.output,"0"*64)

    def test_never_overwrites_directory(self):
        lock=self.capture()["lock_sha256"]; self.output.mkdir()
        sentinel=self.output/"keep.txt";sentinel.write_text("keep")
        with self.assertRaises(FileExistsError):restore(self.snapshot,self.output,lock)
        self.assertEqual(sentinel.read_text(),"keep")

    def test_refuses_unsafe_paths_and_executable_formats(self):
        for name in ("../a.txt","/a.txt","c:/a.txt","a.ps1","nul.txt","aa./a.txt"):
            with self.subTest(name=name),self.assertRaises(ValueError):relative(name)

    def test_file_directory_collision(self):
        with self.assertRaisesRegex(ValueError,"conflict"):assert_paths([("a.txt",),("a.txt","b.txt")])

    def test_content_is_deduplicated_by_hash(self):
        plan=self.d/"plan.json"
        (self.d/"a.txt").write_text("sample text")
        (self.d/"b.txt").write_text("sample text")
        plan.write_text(json.dumps({"kit":"sample","version":"1","materials":[{"path":"a.txt","role":"handout"},{"path":"b.txt","role":"worksheet"}]}))
        result=capture(self.d,plan,self.snapshot)
        self.assertEqual((result["material_count"],result["object_count"]),(2,1))

    def test_capture_restore_cli(self):
        base=[sys.executable,str(BASE/"tool.py")]
        a=subprocess.run(base+["capture",str(BASE),str(BASE/"example-plan.json"),str(self.snapshot)],capture_output=True,check=True)
        r=json.loads(a.stdout);self.assertIn(b"Adam Joseph Rivers",a.stderr)
        b=subprocess.run(base+["restore",str(self.snapshot),str(self.output),"--lock-sha256",r["lock_sha256"]],capture_output=True,check=True)
        self.assertEqual(json.loads(b.stdout),r)
