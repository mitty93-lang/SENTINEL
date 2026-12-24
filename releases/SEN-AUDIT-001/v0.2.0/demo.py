"""Run fictional book-review example through actual CLI calls."""
import argparse,json,subprocess,sys,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);args=p.parse_args();out=args.new_folder.resolve();out.mkdir()
db=out/"desk.sqlite"
def call(action,payload=None):
    command=[sys.executable,"-B",str(root/"desk.py"),str(db),action]
    if payload is not None:
        path=out/("action-"+str(call.count)+".json");call.count+=1
        path.write_text(json.dumps(payload),encoding="utf-8");command.append(str(path))
    return json.loads(subprocess.check_output(command))
call.count=1
def pin(p):return hashlib.sha256(p.read_bytes()).hexdigest()
call("init")
policy=root/"policy.json";call("create",{"case":"fictional-book","policy":str(policy),"sha256":pin(policy)})
for i,name in enumerate(("draft.json","revised.json"),1):
    source=root/name; report=call("submit",{"case":"fictional-book","observations":str(source),"sha256":pin(source),"expected_revision":i-1})
    for f in report["findings"]["findings"]:
        call("review",{"case":"fictional-book","revision":i,"control":f["id"],"decision":"confirmed" if f["status"]=="passed" else "recorded_gap","reason":"Fictional editorial review","expected_sequence":0})
    r=call("show",{"case":"fictional-book"});z=out/f"revision-{i}.zip"
    e=call("export",{"case":"fictional-book","output":str(z),"expected_receipt_sha256":r["receipt_sha256"]})
    assert call("verify",{"case":"fictional-book","archive":str(z),"expected_receipt_sha256":r["receipt_sha256"]})["verified"]
    print(json.dumps({"revision":i,"counts":report["findings"]["counts"],"archive_sha256":e["archive_sha256"]},sort_keys=True))
