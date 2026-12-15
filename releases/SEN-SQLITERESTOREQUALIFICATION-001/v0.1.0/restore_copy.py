import argparse,base64,hashlib,json,os,re,runpy,stat,sys,tempfile,time
from pathlib import Path

base=runpy.run_path(str(Path(__file__).with_name("restore_qualify.py")))
fields,label,stamp,limit,hashval,obj=(base[k] for k in ("fields","label","stamp","limit","hashval","obj"))
sha=lambda x:hashlib.sha256(x).hexdigest()
def report(owner, state, issues, restore, loss, measured=None, installed=False):
    return dict(owner=owner,state=state,issues=issues,declared_incident_restore_seconds=restore,
                declared_recovery_point_age_seconds=loss,local_copy_verify_ns=measured,isolated_copy_created=installed)
def copy_bytes(f,blob):
    f.write(blob);f.flush();os.fsync(f.fileno())
def execute(packet,expected_sha,workspace,name,writer=copy_bytes):
    if workspace.is_symlink() or not workspace.is_dir():raise ValueError("workspace must be an existing non-symlink directory")
    workspace=workspace.resolve(strict=True)
    if not isinstance(name,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,47}\.sqlite",name):raise ValueError("invalid destination basename")
    dest=workspace/name
    with packet.open("rb") as f:data=f.read(8000001)
    if len(data)>8000000 or sha(data)!=hashval(expected_sha):raise ValueError("packet digest or size failure")
    d=json.loads(data,object_pairs_hook=obj)
    fields(d,"schema owner snapshot_base64 snapshot_sha256 expected_records chronology policy")
    if type(d["schema"]) is not int or d["schema"]!=1: raise ValueError("unsupported packet")
    owner=label(d["owner"]); expected=d["expected_records"]
    if not isinstance(expected,dict) or not 1<=len(expected)<=1000: raise ValueError("invalid expected records")
    for k,v in expected.items():label(k);hashval(v)
    fields(d["chronology"],"recovery_point interrupted verified")
    fields(d["policy"],"rto_seconds rpo_seconds")
    point,cut,end=(stamp(d["chronology"][k]) for k in ("recovery_point","interrupted","verified"))
    if not point<=cut<=end:raise ValueError("invalid declared chronology")
    max_restore,max_loss=(limit(d["policy"][k]) for k in ("rto_seconds","rpo_seconds"))
    restore=int((end-cut).total_seconds()); loss=int((cut-point).total_seconds())
    if dest.exists() or dest.is_symlink(): return report(owner,"destination_exists",["choose_a_new_empty_destination"],restore,loss)
    pin=hashval(d["snapshot_sha256"]); encoded=d["snapshot_base64"]
    if encoded is None: return report(owner,"missing",["snapshot_bytes_missing"],restore,loss)
    if not isinstance(encoded,str):raise ValueError("expected base64 snapshot bytes")
    blob=base64.b64decode(encoded,validate=True)
    if not 1<=len(blob)<=4000000:raise ValueError("snapshot size outside bound")
    if sha(blob)!=pin:return report(owner,"integrity_mismatch",["snapshot_digest_mismatch"],restore,loss)
    issues=[]
    if restore>max_restore:issues.append("declared_rto_exceeded")
    if loss>max_loss:issues.append("declared_rpo_exceeded")
    start=time.monotonic_ns()
    with tempfile.TemporaryDirectory(prefix=".restore-stage-",dir=workspace) as td:
        stage=Path(td)/"snapshot"
        try:
            with stage.open("xb") as f:writer(f,blob)
            raw=stage.read_bytes()
        except (InterruptedError,KeyboardInterrupt,OSError):
            return report(owner,"copy_interrupted",["copy_did_not_complete"],restore,loss,time.monotonic_ns()-start)
        if sha(raw)!=pin:return report(owner,"integrity_mismatch",["staged_copy_digest_mismatch"],restore,loss,time.monotonic_ns()-start)
        state,extra=base["check_db"](raw,expected,workspace)
        measured=time.monotonic_ns()-start
        if state!="content_verified" or issues:return report(owner,state if not issues else "policy_or_content_hold",issues+extra,restore,loss,measured)
        try:
            os.link(stage,dest,follow_symlinks=False)
        except FileExistsError:return report(owner,"destination_exists",["destination_created_by_another_operation"],restore,loss,measured)
        except OSError:return report(owner,"destination_unavailable",["exclusive_output_link_not_supported_or_denied"],restore,loss,measured)
    return report(owner,"isolated_copy_verified",[],restore,loss,measured,True)
def main():
    p=argparse.ArgumentParser(description="Materialize one pinned SQLite recovery copy without replacement.")
    p.add_argument("packet",type=Path);p.add_argument("--packet-sha256",required=True)
    p.add_argument("--workspace",type=Path,required=True);p.add_argument("--name",required=True);a=p.parse_args()
    try:r=execute(a.packet,a.packet_sha256,a.workspace,a.name)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"invalid packet or workspace\n")
    print(json.dumps(r,sort_keys=True));return int(not r["isolated_copy_created"])
if __name__=="__main__":sys.exit(main())
