"""Small fictional number-token subset worksheet through actual CLI."""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
root=Path(__file__).resolve().parent;p=argparse.ArgumentParser(description=__doc__);p.add_argument("new_folder",type=Path);a=p.parse_args();out=a.new_folder.resolve();out.mkdir();db=out/"worksheet.sqlite";count=0
def call(action,args=None):
    global count
    cmd=[sys.executable,"-B",str(root/"studio.py"),str(db),action]
    if args is not None:
        count+=1;f=out/f"action-{count:02}.json";f.write_text(json.dumps(args));cmd.append(str(f))
    return json.loads(subprocess.check_output(cmd))
call("init");call("create",{"project":"classroom-book"})
for rev,name in enumerate(("example.json","revised.json"),1):
    f=root/name;call("ingest",{"project":"classroom-book","source":str(f),"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"expected_revision":rev-1})
    r=call("show",{"project":"classroom-book","revision":rev})
    print(json.dumps({"revision":rev,"results":[[x["budget_tokens"],x["status"],x["subset_count"]] for x in r["results"]]}))
    call("choose",{"project":"classroom-book","revision":rev,"budget_tokens":5 if rev==1 else 6,"reason":"classroom-choice","expected_sequence":0})
    r=call("show",{"project":"classroom-book","revision":rev});z=out/f"worksheet-{rev}.zip";args={"project":"classroom-book","revision":rev,"expected_receipt_sha256":r["receipt_sha256"]}
    print(call("export",dict(args,output=str(z))));print(call("verify",dict(args,archive=str(z))))
