"""Local editorial requirement and evidence-reference trace library."""
import argparse,contextlib,csv,hashlib,html,io,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
from legacy.tool import matrix,csv_rows,FIELDS,token,unique
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def wire(x):return (json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def reject(x):raise ValueError("nonfinite JSON")
def parse(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(path,cap=1024*1024,pin=None):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("explicit regular local input required")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap or pin is not None and sha(b)!=pin:raise ValueError("input limit or digest mismatch")
    return b
def digest(v):
    if type(v)is not str or not re.fullmatch(r"[0-9a-f]{64}",v):raise ValueError("exact SHA256 required")
    return v
def check_rev(v,lo=1):
    if type(v)is not int or not lo<=v<=10000:raise ValueError("invalid revision")
    return v
def parse_trace(raw):
    d=parse(raw)
    m=matrix(d)
    if len(m["requirements"])>500 or len(m["tests"])>1000 or m["link_count"]>5000:raise ValueError("local workspace item limit")
    m["input_sha256"]=sha(raw)
    return m
@contextlib.contextmanager
def db(path,write=False,check_schema=True):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("initialize private database")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if check_schema and {r[1] for r in c.execute("PRAGMA table_info(projects)")}!={"id","head","inventory_pin"}:raise ValueError("unpinned or unsupported database schema")
        with c:yield c
def inventory(records):
    return sha(wire([{"revision":r["revision"],"source_sha256":r["source_sha256"],"parent_sha256":r["parent_sha256"],"matrix_sha256":sha(wire(r["matrix"]))} for r in records]))
def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(path,True,check_schema=False) as c:c.executescript("""CREATE TABLE projects(id TEXT PRIMARY KEY, head INTEGER NOT NULL, inventory_pin TEXT NOT NULL);
    CREATE TABLE snapshots(project_id TEXT NOT NULL, rev INTEGER NOT NULL, parent_pin TEXT, pin TEXT NOT NULL, raw BLOB NOT NULL, result BLOB NOT NULL, PRIMARY KEY(project_id,rev),FOREIGN KEY(project_id) REFERENCES projects(id));""")
    return {"initialized":True}
def states(m):
    out={}
    for r,ids in m["requirements"].items():
        v=[m["tests"][t]["outcome"] for t in ids]
        out[r]="no_test" if not v else "has_failure" if "fail" in v else "awaiting_evidence" if "not_run" in v else "all_recorded_pass"
    return out
def change(a,b):
    ar,br=set(a["requirements"]),set(b["requirements"]);at,bt=set(a["tests"]),set(b["tests"])
    al={(r,t) for r,ts in a["requirements"].items() for t in ts};bl={(r,t) for r,ts in b["requirements"].items() for t in ts}
    sa,sb=states(a),states(b)
    # Distinguish test outcome/evidence changes from link changes.
    changes=[]
    for t in sorted(at&bt):
        x,y=a["tests"][t],b["tests"][t]
        before={k:x[k] for k in ("outcome","evidence_id")};after={k:y[k] for k in ("outcome","evidence_id")}
        if before!=after:changes.append({"test_id":t,"before":before,"after":after})
    return {"added_requirements":sorted(br-ar),"removed_requirements":sorted(ar-br),"added_tests":sorted(bt-at),"removed_tests":sorted(at-bt),"added_links":[list(x) for x in sorted(bl-al)],"removed_links":[list(x) for x in sorted(al-bl)],"test_record_changes":changes,"requirement_state_changes":[{"requirement_id":r,"before":sa[r],"after":sb[r]} for r in sorted(ar&br) if sa[r]!=sb[r]]}
def history(c,project):
    token(project)
    p=c.execute("SELECT id,head,inventory_pin FROM projects WHERE id=?",(project,)).fetchone()
    if p is None:raise ValueError("unknown project")
    head=check_rev(p["head"],0); pin=digest(p["inventory_pin"])
    result=[]; parent=None
    for s in c.execute("SELECT * FROM snapshots WHERE project_id=? ORDER BY rev",(project,)):
        n=check_rev(s["rev"])
        if n!=len(result)+1 or s["parent_pin"]!=parent or sha(s["raw"])!=s["pin"]:raise ValueError("invalid revision history")
        m=parse_trace(s["raw"])
        if wire(m)!=s["result"]:raise ValueError("stored matrix differs")
        result.append({"revision":n,"source_sha256":s["pin"],"parent_sha256":parent,"matrix":m,"requirement_states":states(m)});parent=s["pin"]
    if head!=len(result) or pin!=inventory(result):raise ValueError("project head or inventory mismatch")
    return result
def selected(c,project,revision):
    check_rev(revision);h=history(c,project)
    if revision>len(h):raise ValueError("unknown revision")
    return h[revision-1]
class Studio:
    def __init__(self,path):self.path=Path(path)
    def create(self,project):
        token(project)
        with db(self.path,True) as c:c.execute("INSERT INTO projects VALUES (?,?,?)",(project,0,inventory([])))
        return {"project":project}
    def ingest(self,project,source,sha256,expected_revision):
        token(project);check_rev(expected_revision,0);b=read(source,pin=digest(sha256));m=parse_trace(b)
        with db(self.path,True) as c:
            h=history(c,project)
            if len(h)!=expected_revision or h and h[-1]["source_sha256"]==sha(b):raise ValueError("stale or duplicate current revision")
            n=len(h)+1;check_rev(n);parent=h[-1]["source_sha256"] if h else None
            c.execute("INSERT INTO snapshots VALUES(?,?,?,?,?,?)",(project,n,parent,sha(b),b,wire(m)))
            h.append({"revision":n,"source_sha256":sha(b),"parent_sha256":parent,"matrix":m,"requirement_states":states(m)})
            updated=c.execute("UPDATE projects SET head=?,inventory_pin=? WHERE id=? AND head=?",(n,inventory(h),project,expected_revision))
            if updated.rowcount!=1:raise ValueError("stale project head")
        return {"project":project,"revision":n,"source_sha256":sha(b),"requirements":len(m["requirements"]),"tests":len(m["tests"])}
    def list(self):
        with db(self.path) as c:
            ids=[r[0] for r in c.execute("SELECT id FROM projects ORDER BY id")]
            return {"projects":[{"project":project,"revisions":len(history(c,project))} for project in ids]}
    def show(self,project,revision):
        with db(self.path) as c:return selected(c,project,revision)
    def summary(self,project):
        with db(self.path) as c:
            h=history(c,project)
            return {"project":project,"head_revision":len(h),"inventory_sha256":inventory(h),"revisions":[{k:x[k] for k in ("revision","source_sha256","parent_sha256","requirement_states")} for x in h]}
    def compare(self,project,before,after):
        check_rev(before);check_rev(after)
        if before>=after:raise ValueError("compare earlier to later revision")
        with db(self.path) as c:
            h=history(c,project)
            if after>len(h):raise ValueError("unknown revision")
            a,b=h[before-1],h[after-1]
        r={"schema":"sentinel.editorial-trace-comparison.v1","project":project,"before":a,"after":b,"delta":change(a["matrix"],b["matrix"]),"credit":CREDIT}
        r["receipt_sha256"]=sha(wire(r));return r
    def bundle(self,project,before,after,expected_receipt_sha256):
        r=self.compare(project,before,after)
        if r["receipt_sha256"]!=digest(expected_receipt_sha256):raise ValueError("receipt mismatch")
        m=r["after"]["matrix"];buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(FIELDS);w.writerows(csv_rows(m))
        esc=lambda x:html.escape(str(x))
        rows="".join("<tr>"+"".join("<td>"+esc(x)+"</td>" for x in (k,v))+"</tr>" for k,v in r["after"]["requirement_states"].items())
        page=("<!doctype html><html lang=en><meta charset=utf-8><title>Editorial trace comparison</title><h1>"+esc(project)+" revision "+str(after)+"</h1><p>Declared outcomes only. Absence is not failure or passage.</p><table><tr><th>Requirement</th><th>Declared state</th></tr>"+rows+"</table><h2>Revision differences</h2><pre>"+esc(json.dumps(r["delta"],indent=2))+"</pre><p>"+CREDIT+"</p></html>").encode()
        files={"comparison.json":wire(r),"matrix.csv":buf.getvalue().encode(),"report.html":page}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        f=io.BytesIO()
        with zipfile.ZipFile(f,"w") as z:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        return f.getvalue()
    def export(self,project,before,after,expected_receipt_sha256,output):
        b=self.bundle(project,before,after,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return {"archive_sha256":sha(b)}
    def verify(self,project,before,after,expected_receipt_sha256,archive):
        b=self.bundle(project,before,after,expected_receipt_sha256)
        if read(archive,cap=len(b))!=b:raise ValueError("archive differs")
        return {"archive_sha256":sha(b),"verified":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");q=p.add_subparsers(dest="cmd",required=True);q.add_parser("init")
    for a in ("create","ingest","list","summary","show","compare","export","verify"):
        q.add_parser(a).add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":d=init(x.db)
        else:
            args=parse(read(x.args)); 
            if type(args)is not dict:raise ValueError("action object required")
            d=getattr(Studio(x.db),x.cmd)(**args)
        print(wire(d).decode(),end="")
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,sqlite3.Error):p.exit(2,"Action rejected: invalid input or inconsistent local history\n")
if __name__=="__main__":main()
