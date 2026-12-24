"""Offline documentary assessment review desk; never acquires data."""
import argparse, contextlib, csv, hashlib, html, io, json, os, re, sqlite3, sys, zipfile
from pathlib import Path
from legacy.tool import evaluate,unique,reject_constant
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
CAP=256*1024
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
def check_id(v):
    if type(v) is not str or not ID.fullmatch(v):raise ValueError("Invalid non-sensitive identifier")
    return v
def integer(v,lo=0):
    if type(v) is not int or v<lo or v>10**9:raise ValueError("Invalid revision")
    return v
def wire(v):return (json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode()
def load(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject_constant)
def sha(b):return hashlib.sha256(b).hexdigest()
def pin_required(pin):
    if type(pin) is not str or not re.fullmatch(r"[0-9a-f]{64}",pin):raise ValueError("Exact SHA-256 pin required")
    return pin
def raw(path,pin=None):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("Explicit regular input required")
    with p.open("rb") as f:b=f.read(CAP+1)
    if len(b)>CAP or pin is not None and (type(pin) is not str or sha(b)!=pin):raise ValueError("Input size or SHA-256 mismatch")
    return b
def bounded(v):
    if type(v) is str and len(v)>512:raise ValueError("Scalar text limit")
    if type(v) is int and abs(v)>10**9:raise ValueError("Integer magnitude limit")
def report_for(rules,obs):
    if type(rules) is not list or not 1<=len(rules)<=100 or type(obs) is not dict or len(obs)>100:raise ValueError("Input item limit")
    for x in rules:
        if type(x) is dict:bounded(x.get("expected"))
    for v in obs.values():bounded(v)
    return evaluate(rules,obs)
@contextlib.contextmanager
def db(path,write=False):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("Initialize a private database first")
    with contextlib.closing(sqlite3.connect(p,timeout=10)) as c:
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with c:yield c
def init(path):
    p=Path(path)
    fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with db(p,True) as c:
        c.executescript("""CREATE TABLE cases(id TEXT PRIMARY KEY,policy BLOB NOT NULL,pin TEXT NOT NULL);
        CREATE TABLE snapshots(case_id TEXT NOT NULL,rev INTEGER NOT NULL,observations BLOB NOT NULL,pin TEXT NOT NULL,findings BLOB NOT NULL,PRIMARY KEY(case_id,rev),FOREIGN KEY(case_id) REFERENCES cases(id));
        CREATE TABLE reviews(case_id TEXT NOT NULL,rev INTEGER NOT NULL,control TEXT NOT NULL,seq INTEGER NOT NULL,decision TEXT NOT NULL,reason TEXT NOT NULL,PRIMARY KEY(case_id,rev,control,seq),FOREIGN KEY(case_id,rev) REFERENCES snapshots(case_id,rev));""")
    return {"initialized":True}
def get(c,case):
    check_id(case); r=c.execute("SELECT * FROM cases WHERE id=?",(case,)).fetchone()
    if r is None or sha(r["policy"])!=r["pin"]:raise ValueError("Case missing or policy inconsistent")
    rules=load(r["policy"]); report_for(rules,{})
    return r,rules
def history(c,case):
    p,rules=get(c,case); out=[]
    for s in c.execute("SELECT * FROM snapshots WHERE case_id=? ORDER BY rev",(case,)):
        n=integer(s["rev"],1)
        if n!=len(out)+1 or sha(s["observations"])!=s["pin"]:raise ValueError("Snapshot integrity mismatch")
        a=report_for(rules,load(s["observations"]))
        if wire(a)!=s["findings"]:raise ValueError("Stored findings mismatch")
        findings={x["id"]:x["status"] for x in a["findings"]}; seen={}; reviews=[]
        for r in c.execute("SELECT control,seq,decision,reason FROM reviews WHERE case_id=? AND rev=? ORDER BY control,seq",(case,n)):
            k=check_id(r["control"]); seq=integer(r["seq"],1)
            if k not in findings or seq!=seen.get(k,0)+1 or r["decision"] not in ("confirmed","recorded_gap") or (r["decision"]=="confirmed")!=(findings[k]=="passed") or type(r["reason"]) is not str or not r["reason"].strip() or len(r["reason"])>500:raise ValueError("Review integrity mismatch")
            seen[k]=seq;reviews.append(dict(r))
        # Reasons intentionally omitted from public-facing report. Bind local reason digest only; no claim of identity.
        current={r["control"]:{"control":r["control"],"seq":r["seq"],"decision":r["decision"]} for r in reviews}
        out.append({"revision":n,"source_sha256":s["pin"],"findings":a,"reviews":list(current.values()),"history_sha256":sha(wire(reviews)),"review_complete":set(current)==set(findings)})
    orphan=c.execute("SELECT COUNT(*) FROM reviews r LEFT JOIN snapshots s ON r.case_id=s.case_id AND r.rev=s.rev WHERE r.case_id=? AND s.rev IS NULL",(case,)).fetchone()[0]
    if orphan:raise ValueError("Orphaned review history")
    return p,out
class Desk:
    def __init__(self,path):self.path=Path(path)
    def create(self,case,policy,sha256):
        check_id(case); p=raw(policy,pin_required(sha256)); report_for(load(p),{})
        with db(self.path,True) as c:c.execute("INSERT INTO cases VALUES(?,?,?)",(case,p,sha(p)))
        return {"case":case,"policy_sha256":sha(p)}
    def submit(self,case,observations,sha256,expected_revision):
        check_id(case); integer(expected_revision); b=raw(observations,pin_required(sha256))
        with db(self.path,True) as c:
            p,h=history(c,case)
            if len(h)!=expected_revision:raise ValueError("Stale case revision")
            if h and h[-1]["source_sha256"]==sha(b):raise ValueError("Identical current snapshot")
            a=report_for(load(p["policy"]),load(b)); n=len(h)+1
            c.execute("INSERT INTO snapshots VALUES(?,?,?,?,?)",(case,n,b,sha(b),wire(a)))
        return {"case":case,"revision":n,"findings":a}
    def review(self,case,revision,control,decision,reason,expected_sequence):
        check_id(case);check_id(control);integer(revision,1);integer(expected_sequence)
        if type(decision) is not str or decision not in ("confirmed","recorded_gap") or type(reason) is not str or not reason.strip() or len(reason)>500:raise ValueError("Invalid explicit decision/reason")
        with db(self.path,True) as c:
            p,h=history(c,case)
            if not h or revision!=len(h):raise ValueError("Only current revision may be reviewed")
            current=h[-1]; f=next((x for x in current["findings"]["findings"] if x["id"]==control),None)
            if f is None or (decision=="confirmed")!=(f["status"]=="passed"):raise ValueError("Disposition does not match finding")
            seq=next((x["seq"] for x in current["reviews"] if x["control"]==control),0)
            if seq!=expected_sequence:raise ValueError("Stale review sequence")
            c.execute("INSERT INTO reviews VALUES(?,?,?,?,?,?)",(case,revision,control,seq+1,decision,reason))
        return {"case":case,"revision":revision,"control":control,"sequence":seq+1,"decision":decision}
    def show(self,case):
        with db(self.path) as c:
            p,h=history(c,case); d={"schema":"sentinel.documentary-assessment.v1","case":case,"policy_sha256":p["pin"],"history":h,"current_revision":len(h),"credit":CREDIT}
            d["receipt_sha256"]=sha(wire(d));return d
    def list(self):
        with db(self.path) as c:
            return {"cases":[{"case":r[0],"revision":r[1]} for r in c.execute("SELECT cases.id,COUNT(snapshots.rev) FROM cases LEFT JOIN snapshots ON cases.id=snapshots.case_id GROUP BY cases.id ORDER BY cases.id")]}
    def bundle(self,case,expected_receipt_sha256):
        report=self.show(case)
        if report["receipt_sha256"]!=expected_receipt_sha256 or not report["history"] or not report["history"][-1]["review_complete"]:raise ValueError("Unreviewed, stale or unpinned report")
        h=report["history"][-1]; buf=io.StringIO(newline="");w=csv.writer(buf,lineterminator="\n")
        w.writerow(["control","evidence","status","decision"])
        decisions={x["control"]:x["decision"] for x in h["reviews"]}
        for f in h["findings"]["findings"]:w.writerow([f["id"],f["evidence"],f["status"],decisions[f["id"]]])
        esc=lambda x:html.escape(str(x))
        table="".join("<tr>"+"".join("<td>"+esc(v)+"</td>" for v in (f["id"],f["evidence"],f["status"],decisions[f["id"]]))+"</tr>" for f in h["findings"]["findings"])
        page=("<!doctype html><html lang=en><meta charset=utf-8><title>Assessment review</title><h1>Documentary assessment: "+esc(case)+"</h1><p>Reviewed revision "+str(h["revision"])+"; recorded gaps remain gaps.</p><table><thead><tr><th>Control</th><th>Evidence</th><th>Finding</th><th>Disposition</th></tr></thead><tbody>"+table+"</tbody></table><p>"+CREDIT+"</p></html>").encode()
        files={"report.json":wire(report),"findings.csv":buf.getvalue().encode(),"report.html":page}
        files["SHA256SUMS"]="".join(f"{sha(b)}  {n}\n" for n,b in sorted(files.items())).encode()
        zbuf=io.BytesIO()
        with zipfile.ZipFile(zbuf,"w") as z:
            for n,b in sorted(files.items()):
                i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
        return zbuf.getvalue(),{"archive_sha256":sha(zbuf.getvalue()),"revision":h["revision"],"findings":len(h["findings"]["findings"])}
    def export(self,case,output,expected_receipt_sha256):
        b,r=self.bundle(case,expected_receipt_sha256)
        with Path(output).open("xb") as f:f.write(b)
        return r
    def verify(self,case,archive,expected_receipt_sha256):
        b,r=self.bundle(case,expected_receipt_sha256)
        p=Path(archive)
        if p.is_symlink() or not p.is_file():raise ValueError("Regular archive required")
        with p.open("rb") as f:
            if f.read(len(b)+1)!=b:raise ValueError("Archive differs")
        return dict(r,verified=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("db");a=p.add_subparsers(dest="cmd",required=True);a.add_parser("init")
    for name in ("create","submit","review","show","list","export","verify"):
        q=a.add_parser(name);q.add_argument("args",type=Path)
    x=p.parse_args()
    try:
        if x.cmd=="init":r=init(x.db)
        else:
            d=load(raw(x.args))
            if type(d) is not dict:raise ValueError("Action JSON object required")
            r=getattr(Desk(x.db),x.cmd)(**d)
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,OverflowError,RecursionError,OSError,sqlite3.Error) as e:p.exit(2,"Action rejected: invalid input or inconsistent local review state\n")
if __name__=="__main__":main()
