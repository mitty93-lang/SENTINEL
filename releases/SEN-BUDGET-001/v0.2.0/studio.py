"""Small fictional classroom token-subset worksheet; no real budgets or task assignments."""
import argparse,contextlib,csv,hashlib,html,io,itertools,json,os,re,sqlite3,sys,zipfile
from pathlib import Path
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
TOKEN=re.compile(r"[a-z][a-z0-9_-]{0,39}",re.ASCII)
def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out
def reject(_):raise ValueError("nonfinite JSON")
def parse(b):
    if type(b)is not bytes:raise ValueError("canonical BLOB required")
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
def pin(v):
    if type(v)is not str or not re.fullmatch("[0-9a-f]{64}",v):raise ValueError("exact SHA256 required")
    return v
def integer(v,lo=0,hi=10000):
    if type(v)is not int or not lo<=v<=hi:raise ValueError("invalid integer")
    return v
def ident(v):
    if type(v)is not str or not re.fullmatch("classroom-[a-z0-9][a-z0-9_-]{0,24}",v):raise ValueError("fictional classroom identifier required")
    return v
def raw(path,cap=262144,expected=None):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("regular local input required")
    with p.open("rb") as f:b=f.read(cap+1)
    if len(b)>cap or expected is not None and sha(b)!=expected:raise ValueError("size or SHA mismatch")
    return b
def analyze(b):
    d=parse(b)
    if type(d)is not dict or set(d)!={"schema","budgets","cells"} or d["schema"]!="sentinel.classroom-token-worksheet.v1":raise ValueError("invalid worksheet schema")
    budgets=d["budgets"]; cells=d["cells"]
    if type(budgets)is not list or not 1<=len(budgets)<=5 or type(cells)is not list or not 1<=len(cells)<=6:raise ValueError("worksheet limit")
    budgets=[integer(x,0,12) for x in budgets]
    if len(set(budgets))!=len(budgets):raise ValueError("duplicate token total")
    fixed=[]; optional=[]; seen=set()
    for row in cells:
        if type(row)is not dict or set(row)!={"id","tokens","fixed"}:raise ValueError("cell fields")
        k=row["id"]
        if type(k)is not str or not re.fullmatch("proofread-[a-f]",k) or k in seen or type(row["fixed"]) is not bool:raise ValueError("fixed fictional classroom labels only")
        seen.add(k); integer(row["tokens"],1,4); (fixed if row["fixed"] else optional).append(row)
    fixed.sort(key=lambda r:r["id"]);optional.sort(key=lambda r:r["id"]);base=sum(x["tokens"] for x in fixed)
    all_sets=[]
    for size in range(len(optional)+1):
        for opt in itertools.combinations(optional,size):
            rows=sorted([*fixed,*opt],key=lambda x:x["id"])
            all_sets.append({"cells":[x["id"] for x in rows],"tokens":sum(x["tokens"] for x in rows)})
    all_sets.sort(key=lambda r:(r["tokens"],r["cells"]))
    results=[]
    for total in sorted(budgets):
        feasible=[x for x in all_sets if x["tokens"]<=total]
        results.append({"budget_tokens":total,"fixed_tokens":base,"status":"has_subsets" if feasible else "no_subsets","feasible_subsets":feasible,"subset_count":len(feasible)})
    return {"source_sha256":sha(b),"results":results}
def workspace_pin(c):
    rows=[[ident(r["id"]),integer(r["head"]),pin(r["inventory"])] for r in c.execute("SELECT id,head,inventory FROM projects ORDER BY id")]
    if c.execute("PRAGMA foreign_key_check").fetchone() is not None or c.execute("SELECT COUNT(*) FROM snapshots s LEFT JOIN projects p ON s.project=p.id WHERE p.id IS NULL").fetchone()[0] or c.execute("SELECT COUNT(*) FROM choices c LEFT JOIN snapshots s ON c.project=s.project AND c.rev=s.rev WHERE s.rev IS NULL").fetchone()[0]:raise ValueError("orphan workspace records")
    return sha(wire(rows))
def workspace_check(c):
    if {r[1] for r in c.execute("PRAGMA table_info(projects)")}!={"id","head","inventory"} or {r[1] for r in c.execute("PRAGMA table_info(workspace)")}!={"id","seal"}:raise ValueError("unpinned schema")
    rows=c.execute("SELECT id,seal FROM workspace").fetchall()
    if len(rows)!=1 or rows[0]["id"]!=1 or pin(rows[0]["seal"])!=workspace_pin(c):raise ValueError("workspace inventory mismatch")
def reseal(c):
    if c.execute("UPDATE workspace SET seal=? WHERE id=1",(workspace_pin(c),)).rowcount!=1:raise ValueError("workspace seal absent")
@contextlib.contextmanager
def db(path,write=False,check=True):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("initialize local database")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        if check:workspace_check(c)
        with c:yield c
def init(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(path,True,False) as c:
        c.executescript("""CREATE TABLE projects(id TEXT PRIMARY KEY,head INTEGER NOT NULL,inventory TEXT NOT NULL);
        CREATE TABLE snapshots(project TEXT NOT NULL,rev INTEGER NOT NULL,source BLOB NOT NULL,pin TEXT NOT NULL,result BLOB NOT NULL,choicehead INTEGER NOT NULL,choicepin TEXT NOT NULL,PRIMARY KEY(project,rev),FOREIGN KEY(project) REFERENCES projects(id));
        CREATE TABLE choices(project TEXT NOT NULL,rev INTEGER NOT NULL,seq INTEGER NOT NULL,budget INTEGER NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(project,rev,seq),FOREIGN KEY(project,rev) REFERENCES snapshots(project,rev));
        CREATE TABLE workspace(id INTEGER PRIMARY KEY CHECK(id=1), seal TEXT NOT NULL);""")
        c.execute("INSERT INTO workspace VALUES(1,?)",(workspace_pin(c),))
    return {"initialized":True}
def history(c,project):
    ident(project);p=c.execute("SELECT * FROM projects WHERE id=?",(project,)).fetchone()
    if p is None:raise ValueError("unknown project")
    inv=[];out=[]
    for s in c.execute("SELECT * FROM snapshots WHERE project=? ORDER BY rev",(project,)):
        n=integer(s["rev"],1);b=s["source"]
        if n!=len(inv)+1 or type(b)is not bytes or type(s["result"])is not bytes or sha(b)!=pin(s["pin"]):raise ValueError("invalid revision storage")
        result=analyze(b)
        if wire(result)!=s["result"]:raise ValueError("stored result mismatch")
        feasible={r["budget_tokens"] for r in result["results"] if r["status"]=="has_subsets"}
        choices=[dict(r) for r in c.execute("SELECT seq,budget,reason FROM choices WHERE project=? AND rev=? ORDER BY seq",(project,n))]
        for i,r in enumerate(choices,1):
            if integer(r["seq"],1)!=i or integer(r["budget"],0,12) not in feasible:raise ValueError("invalid persisted token example choice")
            if r["reason"] not in ("classroom-choice","classroom-revised"):raise ValueError("fictional example reason only")
        cp=sha(wire(choices))
        if integer(s["choicehead"])!=len(choices) or pin(s["choicepin"])!=cp:raise ValueError("choice inventory mismatch")
        inv.append([n,s["pin"],sha(s["result"]),len(choices),cp]);out.append({"revision":n,**result,"choices":choices,"selected_budget":choices[-1]["budget"] if choices else None})
    if integer(p["head"])!=len(inv) or pin(p["inventory"])!=sha(wire(inv)):raise ValueError("project inventory mismatch")
    return inv,out
def write_project(c,project,inv):
    c.execute("UPDATE projects SET head=?,inventory=? WHERE id=?",(len(inv),sha(wire(inv)),project));reseal(c)
class Studio:
    def __init__(self,path):self.path=Path(path)
    def create(self,project):
        ident(project)
        with db(self.path,True) as c:
            c.execute("INSERT INTO projects VALUES(?,?,?)",(project,0,sha(wire([]))));reseal(c)
        return {"project":project}
    def list(self):
        with db(self.path) as c:
            ids=[r[0] for r in c.execute("SELECT id FROM projects ORDER BY id")]
            return {"projects":[{"project":p,"head":len(history(c,p)[0])} for p in ids]}
    def ingest(self,project,source,sha256,expected_revision):
        integer(expected_revision);b=raw(source,expected=pin(sha256));a=analyze(b);empty=sha(wire([]))
        with db(self.path,True) as c:
            inv,h=history(c,project)
            if len(h)!=expected_revision or inv and inv[-1][1]==sha(b):raise ValueError("stale or duplicate current revision")
            n=len(h)+1;integer(n,1);r=wire(a)
            c.execute("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?)",(project,n,b,sha(b),r,0,empty));inv.append([n,sha(b),sha(r),0,empty]);write_project(c,project,inv)
        return {"project":project,"revision":n,"source_sha256":sha(b)}
    def choose(self,project,revision,budget_tokens,reason,expected_sequence):
        integer(revision,1);integer(budget_tokens,0,12);integer(expected_sequence)
        if reason not in ("classroom-choice","classroom-revised"):raise ValueError("fictional example reason only")
        with db(self.path,True) as c:
            inv,h=history(c,project)
            if not h or revision!=len(h) or len(h[-1]["choices"])!=expected_sequence:raise ValueError("stale scenario revision or choice")
            row=h[-1]
            if not any(r["budget_tokens"]==budget_tokens and r["status"]=="has_subsets" for r in row["results"]):raise ValueError("choose an existing token scenario with a subset")
            n=expected_sequence+1;integer(n,1);choices=row["choices"]+[{"seq":n,"budget":budget_tokens,"reason":reason}];q=sha(wire(choices))
            c.execute("INSERT INTO choices VALUES(?,?,?,?,?)",(project,revision,n,budget_tokens,reason));c.execute("UPDATE snapshots SET choicehead=?,choicepin=? WHERE project=? AND rev=?",(n,q,project,revision));inv[-1][3:]=[n,q];write_project(c,project,inv)
        return {"revision":revision,"sequence":n,"budget_tokens":budget_tokens}
    def show(self,project,revision):
        integer(revision,1)
        with db(self.path) as c:
            inv,h=history(c,project)
            if revision>len(h):raise ValueError("unknown revision")
            r={"schema":"sentinel.editorial-capacity-report.v1","project":project,**h[revision-1],"credit":CREDIT}
            r["receipt_sha256"]=sha(wire(r));return r
    def summary(self,project):
        with db(self.path) as c:
            inv,h=history(c,project)
            return {"project":project,"head":len(h),"inventory_sha256":sha(wire(inv)),"revisions":[{"revision":x["revision"],"source_sha256":x["source_sha256"],"selected_budget":x["selected_budget"]} for x in h]}
    def bundle(self,project,revision,expected_receipt_sha256):
        r=self.show(project,revision)
        if r["receipt_sha256"]!=pin(expected_receipt_sha256):raise ValueError("receipt mismatch")
        buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n");w.writerow(["budget_tokens","status","fixed_tokens","subset_count","selected_example"])
        for x in r["results"]:w.writerow([x[k] for k in ("budget_tokens","status","fixed_tokens","subset_count")]+[x["budget_tokens"]==r["selected_budget"]])
        esc=lambda x:html.escape(str(x))
        table="".join("<tr>"+"".join("<td>"+esc(x[k])+"</td>" for k in ("budget_tokens","status","fixed_tokens","subset_count"))+"</tr>" for x in r["results"])
        page=("<!doctype html><html lang=en><meta charset=utf-8><title>Editorial capacity</title><h1>"+esc(project)+" comparison</h1><p>Abstract classroom tokens only; every feasible subset is listed in JSON. Recorded example: "+esc(r["selected_budget"])+"</p><table><tr><th>Tokens</th><th>Status</th><th>Fixed tokens</th><th>Subset count</th></tr>"+table+"</table><p>"+CREDIT+"</p></html>").encode()
        files={"report.json":wire(r),"scenarios.csv":buf.getvalue().encode(),"report.html":page};files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        z=io.BytesIO()
        with zipfile.ZipFile(z,"w") as f:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;f.writestr(i,b)
        return z.getvalue()
    def export(self,project,revision,expected_receipt_sha256,output):
        b=self.bundle(project,revision,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return {"archive_sha256":sha(b)}
    def verify(self,project,revision,expected_receipt_sha256,archive):
        b=self.bundle(project,revision,expected_receipt_sha256)
        if raw(archive,len(b))!=b:raise ValueError("archive differs")
        return {"archive_sha256":sha(b),"verified":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");q=p.add_subparsers(dest="cmd",required=True);q.add_parser("init")
    for a in ("create","list","ingest","choose","show","summary","export","verify"):q.add_parser(a).add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":r=init(x.db)
        else:
            args=parse(raw(x.args))
            if type(args)is not dict:raise ValueError("action object required")
            r=getattr(Studio(x.db),x.cmd)(**args)
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,OSError,OverflowError,RecursionError,sqlite3.Error):p.exit(2,"Action rejected: invalid input or inconsistent local capacity workbook\n")
if __name__=="__main__":main()
