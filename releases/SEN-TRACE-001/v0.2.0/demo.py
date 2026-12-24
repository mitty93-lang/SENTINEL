"""Complete fictional edition comparison through the native CLI."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);a=p.parse_args();out=a.new_folder.resolve();out.mkdir();db=out/"trace.sqlite"
count=0
def call(action,payload=None):
    global count
    cmd=[sys.executable,"-B",str(root/"studio.py"),str(db),action]
    if payload is not None:
        count+=1;f=out/f"action-{count:02}.json";f.write_text(json.dumps(payload),encoding="utf-8");cmd.append(str(f))
    return json.loads(subprocess.check_output(cmd))
call("init");call("create",{"project":"BOOK"})
for n,name in enumerate(("draft.json","revised.json")):
    source=root/name
    call("ingest",{"project":"BOOK","source":str(source),"sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"expected_revision":n})
r=call("compare",{"project":"BOOK","before":1,"after":2})
print(json.dumps(r["delta"],indent=2))
args={"project":"BOOK","before":1,"after":2,"expected_receipt_sha256":r["receipt_sha256"]}
path=str(out/"editorial-comparison.zip");print(call("export",dict(args,output=path)));print(call("verify",dict(args,archive=path)))
