"""Offline fictional editorial follow-up register and dated documentary review."""
import argparse,contextlib,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from legacy.tool import audit,time,word,fields,pairs
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def reject(v):raise ValueError("nonfinite JSON")
def parse(b):return json.loads(b.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject)
def pin(v):
    if type(v)is not str or not re.fullmatch("[0-9a-f]{64}",v):raise ValueError("exact SHA256 required")
    return v
def integer(v,lo=0):
    if type(v)is not int or not lo<=v<=10000:raise ValueError("invalid revision")
    return v
def raw(p,cap=262144):
    p=Path(p)
    if p.is_symlink() or not p.is_file():raise ValueError("explicit regular input required")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap:raise ValueError("input limit")
    return b
@contextlib.contextmanager
def db(path,write=False,check_schema=True):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("initialize local database")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if check_schema and {r[1] for r in c.execute("PRAGMA table_info(projects)")}!={"id","head","inventory"}:raise ValueError("unpinned schema")
        with c:yield c
def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(path,True,False) as c:c.executescript("""CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER NOT NULL,inventory TEXT NOT NULL);
    CREATE TABLE events(project TEXT NOT NULL,seq INTEGER NOT NULL,kind TEXT NOT NULL,body BLOB NOT NULL,PRIMARY KEY(project,seq),FOREIGN KEY(project) REFERENCES projects(id));""")
    return {"initialized":True}
def replay(events):
    plans={};revisions={};results={}
    for n,e in enumerate(events,1):
        fields(e,"seq kind body");s=integer(e["seq"],1);kind=e["kind"];v=e["body"]
        if s!=n:raise ValueError("event sequence mismatch")
        if kind=="plan":
            fields(v,"id revision changed_at due_at");k=word(v["id"]);r=word(v["revision"])
            if time(v["due_at"])<time(v["changed_at"]):raise ValueError("due precedes change")
            if k in plans and (v["changed_at"]<=plans[k]["changed_at"] or r in revisions[k]):raise ValueError("revision reused or not newer")
            if k not in revisions:revisions[k]={}
            revisions[k][r]=v;plans[k]=v
        elif kind=="result":
            fields(v,"id plan revision observed_at outcome evidence");k=word(v["id"]);p=word(v["plan"]);r=word(v["revision"]);word(v["evidence"]);time(v["observed_at"])
            if k in results or p not in revisions or r not in revisions[p] or v["outcome"] not in ("pass","fail","inconclusive"):raise ValueError("invalid result reference")
            results[k]=v
        else:raise ValueError("unknown event")
    return {"plans":list(plans.values()),"results":list(results.values())}
def history(c,project):
    word(project); p=c.execute("SELECT * FROM projects WHERE id=?",(project,)).fetchone()
    if p is None:raise ValueError("unknown project")
    rows=[]
    for r in c.execute("SELECT seq,kind,body FROM events WHERE project=? ORDER BY seq",(project,)):
        if type(r["body"]) is not bytes:raise ValueError("event body must be canonical BLOB")
        body=parse(r["body"])
        if wire(body)!=r["body"]:raise ValueError("noncanonical body")
        rows.append({"seq":r["seq"],"kind":r["kind"],"body":body})
    if integer(p["head"])!=len(rows) or pin(p["inventory"])!=sha(wire(rows)):raise ValueError("project inventory mismatch")
    replay(rows);return rows
class Studio:
    def __init__(self,path):self.path=Path(path)
    def create(self,project):
        word(project)
        with db(self.path,True) as c:c.execute("INSERT INTO projects VALUES(?,?,?)",(project,0,sha(wire([]))))
        return {"project":project}
    def list(self):
        with db(self.path) as c:
            ids=[r[0] for r in c.execute("SELECT id FROM projects ORDER BY id")]
            return {"projects":[{"project":p,"head":len(history(c,p))} for p in ids]}
    def journal(self,project):
        with db(self.path) as c:
            h=history(c,project)
            return {"project":project,"head":len(h),"inventory_sha256":sha(wire(h)),"events":h}
    def add(self,project,expected_sequence,kind,record):
        word(project);integer(expected_sequence)
        with db(self.path,True) as c:
            h=history(c,project)
            if expected_sequence!=len(h):raise ValueError("stale journal")
            n=len(h)+1;integer(n,1);e={"seq":n,"kind":kind,"body":record};new=h+[e];replay(new)
            c.execute("INSERT INTO events VALUES(?,?,?,?)",(project,n,kind,wire(record)))
            c.execute("UPDATE projects SET head=?,inventory=? WHERE id=?",(n,sha(wire(new)),project))
        return {"sequence":n,"inventory_sha256":sha(wire(new))}
    def plan(self,project,expected_sequence,record):return self.add(project,expected_sequence,"plan",record)
    def record(self,project,expected_sequence,record):return self.add(project,expected_sequence,"result",record)
    def report(self,project,sequence,as_of):
        integer(sequence,1);time(as_of)
        with db(self.path) as c:
            h=history(c,project)
            if sequence>len(h):raise ValueError("unknown journal snapshot")
            selected=h[:sequence]
        x=replay(selected);packet={"schema":1,"as_of":as_of,**x};a=audit(packet)
        r={"schema":"sentinel.editorial-followup.v1","project":project,"sequence":sequence,"inventory_sha256":sha(wire(selected)),"as_of":as_of,"packet":packet,"native_report":a,"credit":CREDIT}
        r["receipt_sha256"]=sha(wire(r));return r
    def bundle(self,project,sequence,as_of,expected_receipt_sha256):
        r=self.report(project,sequence,as_of)
        if r["receipt_sha256"]!=pin(expected_receipt_sha256):raise ValueError("receipt mismatch")
        rows=r["native_report"]["plans"];buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(("plan","revision","due","documentary_status","overdue_unverified","recorded_late"))
        for a in rows:w.writerow([a[k] for k in ("plan","revision","due_at","status","overdue_unverified","recorded_late")])
        esc=lambda v:html.escape(str(v))
        table="".join("<tr>"+"".join("<td>"+esc(a[k])+"</td>" for k in ("plan","revision","due_at","status","overdue_unverified","recorded_late"))+"</tr>" for a in rows)
        page=("<!doctype html><html lang=en><meta charset=utf-8><title>Editorial follow-up</title><h1>"+esc(project)+"</h1><p>Recorded as of "+esc(as_of)+". Declared records only.</p><table><tr><th>Plan</th><th>Revision</th><th>Due</th><th>Status</th><th>Overdue</th><th>Late</th></tr>"+table+"</table><p>"+CREDIT+"</p></html>").encode()
        files={"report.json":wire(r),"summary.csv":buf.getvalue().encode(),"report.html":page}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        return buf.getvalue()
    def export(self,project,sequence,as_of,expected_receipt_sha256,output):
        b=self.bundle(project,sequence,as_of,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return {"archive_sha256":sha(b)}
    def verify(self,project,sequence,as_of,expected_receipt_sha256,archive):
        b=self.bundle(project,sequence,as_of,expected_receipt_sha256)
        if raw(archive,len(b))!=b:raise ValueError("archive differs")
        return {"archive_sha256":sha(b),"verified":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");q=p.add_subparsers(dest="cmd",required=True);q.add_parser("init")
    for a in ("create","list","journal","plan","record","report","export","verify"):q.add_parser(a).add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":r=init(x.db)
        else:
            args=parse(raw(x.args))
            if type(args)is not dict:raise ValueError("action object required")
            r=getattr(Studio(x.db),x.cmd)(**args)
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,sqlite3.Error):p.exit(2,"Action rejected: invalid input or inconsistent local journal\n")
if __name__=="__main__":main()
