import json, tempfile, subprocess, unittest, sys
from pathlib import Path
T=Path(__file__).resolve().with_name("tool.py")
class CLI(unittest.TestCase):
    def invoke(self,s,code):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"data.json"; f.write_text(s)
            p=subprocess.run([sys.executable,str(T),str(f)],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,code)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            if code<2: self.assertEqual(json.loads(p.stdout)["needs_review"],code)
    def test_approved(self): self.invoke(T.with_name("example.json").read_text(),0)
    def test_review(self): self.invoke('{"schema":1,"required_components":["app","sdk"],"allowed_apis":[{"id":"NSPrivacyAccessedAPICategoryUserDefaults","reasons":["CA92.1"]}],"allowed_data":[{"id":"NSPrivacyCollectedDataTypeEmailAddress","allow_linked":true,"purposes":["NSPrivacyCollectedDataTypePurposeAppFunctionality"]}],"manifests":[{"id":"app","plist":{"NSPrivacyTracking":false,"NSPrivacyCollectedDataTypes":[{"NSPrivacyCollectedDataType":"NSPrivacyCollectedDataTypeEmailAddress","NSPrivacyCollectedDataTypeLinked":true,"NSPrivacyCollectedDataTypeTracking":false,"NSPrivacyCollectedDataTypePurposes":["NSPrivacyCollectedDataTypePurposeAppFunctionality"]}]}},{"id":"sdk","plist":{"NSPrivacyTracking":false,"NSPrivacyAccessedAPITypes":[{"NSPrivacyAccessedAPIType":"NSPrivacyAccessedAPICategoryUserDefaults","NSPrivacyAccessedAPITypeReasons":["ZZ99.1"]}]}}]}',1)
    def test_invalid(self): self.invoke('{"schema":1,"schema":1}',2)
