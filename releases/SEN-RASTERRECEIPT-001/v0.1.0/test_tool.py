# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
import json,struct,subprocess,sys,tempfile,unittest,zlib
from hashlib import sha256
from pathlib import Path
TOOL=Path(__file__).resolve().with_name("tool.py")
SIG=bytes.fromhex("89504e470d0a1a0a")
def chunk(tag,data=b""):
    key=tag.encode("ascii")
    return struct.pack(">I",len(data))+key+data+struct.pack(">I",zlib.crc32(key+data))
def header(color=0,depth=8,w=1):
    return chunk("IHDR",struct.pack(">IIBBBBB",w,1,depth,color,0,0,0))
data=chunk("IDAT",zlib.compress(b"\x00\x80"))
end=chunk("IEND")
PNG=SIG+header()+data+end
class CLI(unittest.TestCase):
    def run_cli(self,image):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/"graphic.png"; f.write_bytes(image)
            p=subprocess.run([sys.executable,"-B",str(TOOL),str(f)],capture_output=True,text=True,timeout=15)
            self.assertIn("Adam Joseph Rivers",p.stderr)
            r=json.loads(p.stdout) if p.stdout else None
            if r:
                self.assertEqual(r.pop("input_sha256"),sha256(image).hexdigest())
            return p.returncode,r
    def test_valid(self):
        rc,r=self.run_cli(PNG); self.assertEqual((rc,r["header"]["width"],r["chunk_counts"]["IEND"]),(0,1,1))
    def test_crc(self):
        bad=PNG[:-1]+bytes((PNG[-1]^1,))
        self.assertEqual(self.run_cli(bad),(2,None))
    def test_signature(self):
        self.assertEqual(self.run_cli(PNG[1:]),(2,None))
    def test_iend_missing(self):
        self.assertEqual(self.run_cli(PNG[:-12]),(2,None))
    def test_trailing(self):
        self.assertEqual(self.run_cli(PNG+b"new text"),(2,None))
    def test_truncated_chunk(self):
        self.assertEqual(self.run_cli(PNG[:-3]),(2,None))
    def test_bad_dimensions(self):
        self.assertEqual(self.run_cli(SIG+header(w=0)+data+end),(2,None))
    def test_indexed_palette_required(self):
        self.assertEqual(self.run_cli(SIG+header(color=3,depth=1)+data+end),(2,None))
    def test_indexed_palette_accepted(self):
        body=SIG+header(color=3,depth=1)+chunk("PLTE",b"\x00\x00\x00")+chunk("IDAT",zlib.compress(b"\x00\x00"))+end
        rc,r=self.run_cli(body); self.assertEqual((rc,r["chunk_counts"]["PLTE"]),(0,1))
    def test_idat_order(self):
        self.assertEqual(self.run_cli(SIG+header()+data+chunk("tEXt",b"note\x00test")+data+end),(2,None))
    def test_unknown_critical(self):
        self.assertEqual(self.run_cli(SIG+header()+chunk("TEST")+data+end),(2,None))
    def test_many_notes(self):
        rc,r=self.run_cli(SIG+header()+chunk("tEXt",b"k\x00v")*10000+data+end)
        self.assertEqual((rc,r["chunk_counts"]["tEXt"]),(0,10000))
