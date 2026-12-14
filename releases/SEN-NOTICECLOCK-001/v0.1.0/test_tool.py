import json,subprocess,sys,tempfile,unittest
from pathlib import Path
TOOL=Path(__file__).with_name("tool.py")
BASE=dict(id="case-one",received="2026-12-01",review_due="2026-12-03",release_approved=None,released=None)
class CLI(unittest.TestCase):
    def invoke(self,*rows):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"case.json"
            p.write_text(json.dumps(dict(schema=1,as_of="2026-12-05",entries=rows)))
            t=subprocess.run([sys.executable,str(TOOL),str(p)],capture_output=True,text=True,timeout=12)
            return t.returncode,json.loads(t.stdout) if t.stdout else {}
    def test_workflow(self):
        for c,changes,status in (
            (1,{},"review-overdue"),(0,{"review_due":"2026-12-05"},"awaiting-review"),
            (0,{"release_approved":"2026-12-04"},"approved-awaiting-release"),
            (0,{"release_approved":"2026-12-04","released":"2026-12-04"},"released-with-recorded-approval"),
            (1,{"released":"2026-12-04"},"released-without-timely-approval"),
            (1,{"released":"2026-12-04","release_approved":"2026-12-05"},"released-without-timely-approval"),
            (0,{"received":"2026-12-06","review_due":"2026-12-08"},"future-receipt"),
            (1,{"released":"2026-12-08"},"review-overdue")):
            with self.subTest(status=status,changes=changes):
                rc,data=self.invoke(dict(BASE,**changes))
                self.assertEqual((rc,data["entries"][0]["status"]),(c,status))
    def test_reject(self):
        self.assertEqual(self.invoke(BASE,BASE)[0],2)
        self.assertEqual(self.invoke(dict(BASE,review_due="2026-11-30"))[0],2)
    def test_scale(self):
        rc,data=self.invoke(*(dict(BASE,id=f"case-{i}") for i in range(10000)))
        self.assertEqual((rc,data["needs_review"]),(1,10000))
