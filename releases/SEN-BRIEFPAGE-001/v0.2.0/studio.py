"""Versioned local fictional editorial briefings and deliberate summary/detail export."""
import argparse,contextlib,csv,hashlib,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from legacy.tool import reconcile,render,STATES,tally,pairs,word
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def reject(v):raise ValueError("nonfinite JSON")
def parse(b):
    if type(b)is not bytes:raise ValueError("expected exact BLOB")
    return json.loads(b.decode("utf-8"),object_pairs_hook=pairs,parse_constant=reject)
def pin(v):
    if type(v)is not str or not re.fullmatch("[0-9a-f]{64}",v):raise ValueError("explicit SHA256 required")
    return v
def rev(v,lo=0):
    if type(v)is not int or not lo<=v<=10000:raise ValueError("invalid revision")
    return v
def raw(path,cap=262144,expected=None):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("explicit regular file required")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap or expected is not None and sha(b)!=expected:raise ValueError("input size or pin mismatch")
    return b
def analyze(b):
    d=parse(b)
    title,groups=reconcile(d)
    if len(d["checks"])>500 or len(d["outcomes"])>500:raise ValueError("local briefing limit")
    if any(area.lstrip().startswith(("=","+","-","@")) for area in groups):raise ValueError("formula-like CSV area label")
    counts={g:{k:tally(rows)[k] for k in STATES} for g,rows in sorted(groups.items())}
    total={k:sum(a[k] for a in counts.values()) for k in STATES}
    # Native renderer uses exact source byte digest.
    summary={"title":title,"areas":counts,"total":total,"source_sha256":sha(b)}
    return d,groups,summary
def workspace_pin(c):
    rows=[]
    for p in c.execute("SELECT id,head,inventory FROM projects ORDER BY id"):
        rows.append([word(p["id"]),rev(p["head"]),pin(p["inventory"])])
    if c.execute("PRAGMA foreign_key_check").fetchone() is not None:raise ValueError("orphaned workspace record")
    return sha(wire(rows))
def validate_workspace(c):
    if {r[1] for r in c.execute("PRAGMA table_info(projects)")}!={"id","head","inventory"} or {r[1] for r in c.execute("PRAGMA table_info(workspace_seal)")}!={"id","seal"}:
        raise ValueError("unpinned workspace schema")
    rows=c.execute("SELECT id,seal FROM workspace_seal").fetchall()
    if len(rows)!=1 or rows[0]["id"]!=1 or pin(rows[0]["seal"])!=workspace_pin(c):raise ValueError("workspace inventory seal mismatch")
def reseal(c):
    if c.execute("UPDATE workspace_seal SET seal=? WHERE id=1",(workspace_pin(c),)).rowcount!=1:raise ValueError("workspace seal absent")
@contextlib.contextmanager
def db(path,write=False,check_schema=True):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("initialize private database first")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if check_schema:validate_workspace(c)
        with c:yield c
def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(path,True,False) as c:
        c.executescript("""CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER NOT NULL,inventory TEXT NOT NULL);
        CREATE TABLE snapshots(project TEXT NOT NULL,revision INTEGER NOT NULL,source BLOB NOT NULL,pin TEXT NOT NULL,summary BLOB NOT NULL,PRIMARY KEY(project,revision),FOREIGN KEY(project) REFERENCES projects(id));
        CREATE TABLE workspace_seal(id INTEGER PRIMARY KEY CHECK(id=1),seal TEXT NOT NULL);""")
        c.execute("INSERT INTO workspace_seal VALUES(1,?)",(workspace_pin(c),))
    return {"initialized":True}
def history(c,project):
    word(project);p=c.execute("SELECT * FROM projects WHERE id=?",(project,)).fetchone()
    if p is None:raise ValueError("unknown project")
    inv=[];result=[]
    for s in c.execute("SELECT * FROM snapshots WHERE project=? ORDER BY revision",(project,)):
        n=rev(s["revision"],1); raw_bytes=s["source"]
        if n!=len(inv)+1 or type(raw_bytes)is not bytes or type(s["summary"])is not bytes or sha(raw_bytes)!=pin(s["pin"]):raise ValueError("invalid revision storage")
        d,g,summary=analyze(raw_bytes)
        if wire(summary)!=s["summary"]:raise ValueError("summary mismatch")
        inv.append([n,s["pin"],sha(s["summary"])]);result.append((n,d,g,summary))
    if rev(p["head"])!=len(inv) or pin(p["inventory"])!=sha(wire(inv)):raise ValueError("project inventory mismatch")
    return inv,result
def pick(items,n):
    rev(n,1)
    if n>len(items):raise ValueError("unknown revision")
    return items[n-1]
def difference(a,b):
    keys=sorted(set(a["areas"])|set(b["areas"]))
    delta={g:{k:b["areas"].get(g,{}).get(k,0)-a["areas"].get(g,{}).get(k,0) for k in STATES} for g in keys}
    return {"areas":delta,"total":{k:b["total"][k]-a["total"][k] for k in STATES}}
class Studio:
    def __init__(self,path):self.path=Path(path)
    def create(self,project):
        word(project)
        with db(self.path,True) as c:
            c.execute("INSERT INTO projects VALUES(?,?,?)",(project,0,sha(wire([]))))
            reseal(c)
        return {"project":project}
    def list(self):
        with db(self.path) as c:
            ids=[r[0] for r in c.execute("SELECT id FROM projects ORDER BY id")]
            return {"projects":[{"project":p,"head":len(history(c,p)[0])} for p in ids]}
    def ingest(self,project,source,sha256,expected_revision):
        word(project);rev(expected_revision);b=raw(source,expected=pin(sha256));_,_,s=analyze(b)
        with db(self.path,True) as c:
            inv,h=history(c,project)
            if len(inv)!=expected_revision or inv and inv[-1][1]==sha(b):raise ValueError("stale or duplicate current revision")
            n=len(inv)+1;rev(n,1);sb=wire(s);c.execute("INSERT INTO snapshots VALUES(?,?,?,?,?)",(project,n,b,sha(b),sb))
            inv.append([n,sha(b),sha(sb)]);c.execute("UPDATE projects SET head=?,inventory=? WHERE id=?",(n,sha(wire(inv)),project));reseal(c)
        return {"project":project,"revision":n,"summary":s}
    def summary(self,project):
        with db(self.path) as c:
            inv,h=history(c,project)
            return {"project":project,"head":len(inv),"inventory_sha256":sha(wire(inv)),"revisions":[{"revision":n,"summary":s} for n,d,g,s in h]}
    def report(self,project,revision,view="summary",previous=None):
        rev(revision,1)
        if view not in ("summary","detail"):raise ValueError("explicit supported view required")
        if previous is not None and (rev(previous,1)>=revision):raise ValueError("previous must be earlier")
        with db(self.path) as c:
            inv,h=history(c,project)
            n,d,g,s=pick(h,revision)
            r={"schema":"sentinel.editorial-briefing.v1","project":project,"revision":n,"view":view,"summary":s,"credit":CREDIT}
            if previous is not None:
                _,_,_,old=pick(h,previous);r["previous"]={"revision":previous,"summary":old};r["delta"]=difference(old,s)
            if view=="detail":r["packet"]=d
            page=render(s["title"],g,s["source_sha256"],view=="summary").encode()
        r["receipt_sha256"]=sha(wire(r));return r,page
    def show(self,project,revision,view="summary",previous=None):return self.report(project,revision,view,previous)[0]
    def bundle(self,project,revision,view,previous,expected_receipt_sha256):
        r,page=self.report(project,revision,view,previous)
        if r["receipt_sha256"]!=pin(expected_receipt_sha256):raise ValueError("view or receipt mismatch")
        buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(["area",*STATES])
        for g,a in r["summary"]["areas"].items():w.writerow([g,*[a[k] for k in STATES]])
        files={"briefing.html":page,"report.json":wire(r),"summary.csv":buf.getvalue().encode()}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        z=io.BytesIO()
        with zipfile.ZipFile(z,"w") as f:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;f.writestr(i,b)
        return z.getvalue()
    def export(self,project,revision,view,previous,expected_receipt_sha256,output):
        b=self.bundle(project,revision,view,previous,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return {"archive_sha256":sha(b)}
    def verify(self,project,revision,view,previous,expected_receipt_sha256,archive):
        b=self.bundle(project,revision,view,previous,expected_receipt_sha256)
        if raw(archive,len(b))!=b:raise ValueError("archive differs")
        return {"archive_sha256":sha(b),"verified":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");q=p.add_subparsers(dest="cmd",required=True);q.add_parser("init")
    for a in ("create","list","ingest","summary","show","export","verify"):q.add_parser(a).add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":r=init(x.db)
        else:
            args=parse(raw(x.args))
            if type(args)is not dict:raise ValueError("action object required")
            r=getattr(Studio(x.db),x.cmd)(**args)
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,sqlite3.Error):p.exit(2,"Action rejected: invalid input or inconsistent local briefing\n")
if __name__=="__main__":main()
