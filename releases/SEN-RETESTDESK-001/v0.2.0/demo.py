"""Complete fictional editorial follow-up demonstration via real CLI."""
import argparse,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);a=p.parse_args();out=a.new_folder.resolve();out.mkdir();db=out/"register.sqlite";count=0
def call(action,args=None):
    global count
    cmd=[sys.executable,"-B",str(root/"studio.py"),str(db),action]
    if args is not None:
        count+=1;f=out/f"action-{count:02}.json";f.write_text(json.dumps(args),encoding="utf-8");cmd.append(str(f))
    return json.loads(subprocess.check_output(cmd))
call("init");call("create",{"project":"book"})
rows=json.loads((root/"example.json").read_bytes())
for i,e in enumerate(rows):
    call("plan" if e["kind"]=="plan" else "record",{"project":"book","expected_sequence":i,"record":e["record"]})
    if i+1 in (4,7,8):
        as_of="2026-12-07T12:00:00Z" if i+1==8 else "2026-12-06T18:00:00Z"
        args={"project":"book","sequence":i+1,"as_of":as_of};r=call("report",args);print(json.dumps({"sequence":i+1,"statuses":[[p["plan"],p["status"],p["recorded_late"]] for p in r["native_report"]["plans"]]}))
        z=out/f"followup-{i+1}.zip";args["expected_receipt_sha256"]=r["receipt_sha256"]
        print(call("export",dict(args,output=str(z))));print(call("verify",dict(args,archive=str(z))))
