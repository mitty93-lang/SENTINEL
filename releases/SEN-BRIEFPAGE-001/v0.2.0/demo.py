"""Fictional editorial briefing, both explicit scope choices, native CLI."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);a=p.parse_args();out=a.new_folder.resolve();out.mkdir();db=out/"book.sqlite";count=0
def call(action,args=None):
    global count
    cmd=[sys.executable,"-B",str(root/"studio.py"),str(db),action]
    if args is not None:
        count+=1;f=out/f"action-{count:02}.json";f.write_text(json.dumps(args),encoding="utf-8");cmd.append(str(f))
    return json.loads(subprocess.check_output(cmd))
call("init");call("create",{"project":"book"})
for rev,name in enumerate(("draft.json","revised.json"),1):
    f=root/name;call("ingest",{"project":"book","source":str(f),"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"expected_revision":rev-1})
    for view in ("summary","detail"):
        args={"project":"book","revision":rev,"view":view,"previous":rev-1 if rev>1 else None};r=call("show",args)
        print(json.dumps({"revision":rev,"view":view,"totals":r["summary"]["total"],"delta":r.get("delta")}))
        args["expected_receipt_sha256"]=r["receipt_sha256"];z=out/f"briefing-{rev}-{view}.zip"
        print(call("export",dict(args,output=str(z))));print(call("verify",dict(args,archive=str(z))))
