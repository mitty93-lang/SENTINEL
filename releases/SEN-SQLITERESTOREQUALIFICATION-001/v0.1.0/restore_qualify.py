import argparse,base64,hashlib,json,re,sqlite3,sys,tempfile
from datetime import datetime
from pathlib import Path

def fields(x,keys):
    if not isinstance(x,dict) or set(x)!=set(keys.split()): raise ValueError("unexpected packet fields")
def obj(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError("duplicate JSON field")
        out[k]=v
    return out
def label(x):
    if not isinstance(x,str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",x): raise ValueError("invalid opaque identifier")
    return x
def stamp(x):
    if not isinstance(x,str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",x): raise ValueError("expected UTC timestamp")
    return datetime.strptime(x,"%Y-%m-%dT%H:%M:%SZ")
def limit(x):
    if type(x) is not int or not 0<=x<=10**9: raise ValueError("invalid duration policy")
    return x
def hashval(x):
    if not isinstance(x,str) or not re.fullmatch(r"[0-9a-f]{64}",x): raise ValueError("invalid digest")
    return x
def check_db(raw,expected,workspace=None):
    if not raw.startswith(b'SQLite format 3\x00'): return "corrupted",[]
    with tempfile.TemporaryDirectory(dir=workspace) as td:
        p=Path(td)/"snapshot.sqlite";p.write_bytes(raw)
        try:
            con=sqlite3.connect(p.as_uri()+"?mode=ro&immutable=1",uri=True)
            steps=0
            def budget():
                nonlocal steps
                steps+=1
                return int(steps>20000)
            try:
                con.set_progress_handler(budget,1000)
                con.execute("PRAGMA trusted_schema=OFF")
                con.execute("PRAGMA query_only=ON")
                if con.execute("PRAGMA quick_check(1)").fetchone()!=("ok",): return "corrupted",[]
                dbrow=con.execute("SELECT type,sql FROM sqlite_schema WHERE name = 'restore_records'").fetchone()
                if dbrow is None or dbrow[0]!="table" or not re.match(r"(?i)^CREATE TABLE(?:\s|\()",dbrow[1] or ""): return "incomplete",["record_table_missing_or_not_ordinary"]
                names=[x[1] for x in con.execute("PRAGMA table_xinfo('restore_records')")]
                if names!=["record_id","body"]: return "incomplete",["record_table_shape_mismatch"]
                got={}
                for k,v in con.execute("SELECT record_id, body FROM main.restore_records LIMIT 10001"):
                    if not isinstance(k,str) or not isinstance(v,bytes) or k in got or len(v)>65536: return "incomplete",["invalid_record_shape"]
                    got[k]=hashlib.sha256(v).hexdigest()
                    if len(got)>10000: return "unsupported",["record_budget_exceeded"]
                missing=sum(k not in got for k in expected)
                mismatched=sum(k in got and got[k]!=digest for k,digest in expected.items())
                return ("incomplete" if missing or mismatched else "content_verified"),[
                    name for name,n in (("required_records_missing",missing),("required_body_digest_mismatch",mismatched)) if n]
            finally: con.close()
        except sqlite3.NotSupportedError: return "unsupported",["sqlite_feature_unsupported"]
        except sqlite3.DatabaseError as e:
            if getattr(e,"sqlite_errorcode",None)==sqlite3.SQLITE_INTERRUPT: return "unsupported",["sqlite_work_budget_exceeded"]
            return "corrupted",[]
def main():
    a=argparse.ArgumentParser(description="Qualify an owner-pinned standalone SQLite restore snapshot offline.")
    a.add_argument("packet",type=Path);a.add_argument("--expected-packet-sha256",required=True)
    arg=a.parse_args()
    try:
        cap=8_000_000
        with arg.packet.open("rb") as f: data=f.read(cap+1)
        if len(data)>cap or hashlib.sha256(data).hexdigest()!=hashval(arg.expected_packet_sha256): raise ValueError("packet digest or size failure")
        d=json.loads(data,object_pairs_hook=obj)
        fields(d,"schema owner snapshot_base64 snapshot_sha256 expected_records chronology policy")
        if type(d["schema"]) is not int or d["schema"]!=1: raise ValueError("unsupported packet")
        owner=label(d["owner"]);expected=d["expected_records"]
        if not isinstance(expected,dict) or not 1<=len(expected)<=1000: raise ValueError("invalid expected population")
        for k,v in expected.items(): label(k);hashval(v)
        fields(d["chronology"],"recovery_point interrupted verified")
        fields(d["policy"],"rto_seconds rpo_seconds")
        rto,rpo=(limit(d["policy"][k]) for k in ("rto_seconds","rpo_seconds"))
        point,cut,finish=(stamp(d["chronology"][k]) for k in ("recovery_point","interrupted","verified"))
        if not point<=cut<=finish: raise ValueError("invalid chronology")
        restore=int((finish-cut).total_seconds()); loss=int((cut-point).total_seconds())
        h=hashval(d["snapshot_sha256"]); encoded=d["snapshot_base64"]
        if encoded is None: state,issues="missing",["snapshot_bytes_missing"]
        elif not isinstance(encoded,str): raise ValueError("expected snapshot bytes as base64")
        else:
            blob=base64.b64decode(encoded,validate=True)
            if hashlib.sha256(blob).hexdigest()!=h: state,issues="integrity_mismatch",["snapshot_digest_mismatch"]
            else: state,issues=check_db(blob,expected)
    except (OSError,ValueError,RecursionError) as e:a.exit(2,str(e)+"\n")
    if restore>rto: issues.append("declared_rto_exceeded")
    if loss>rpo: issues.append("declared_rpo_exceeded")
    passed=state=="content_verified" and not issues
    print(json.dumps(dict(owner=owner,state=state,status="ready_for_owner_review" if passed else "hold",
                          declared_restore_seconds=restore,declared_recovery_point_age_seconds=loss,
                          issues=issues,severity="none" if passed else ("high" if state!="content_verified" else "review"),
                          provenance="expected digests supplied locally; timeline declarations not authenticated"),sort_keys=True))
    return int(not passed)
if __name__=="__main__":sys.exit(main())
