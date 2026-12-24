# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Build an offline briefing from approved structured assessment outcomes."""
import argparse
from collections import Counter, defaultdict
from html import escape
import unicodedata
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import sys

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
LIMIT = 2 * 1024 * 1024


def pairs(obj):
    data = {}
    for k,v in obj:
        if k in data:
            raise ValueError("Duplicate JSON field")
        data[k] = v
    return data

def read(path):
    fd = os.open(path, os.O_RDONLY | getattr(os,"O_NONBLOCK",0) | getattr(os,"O_BINARY",0))
    with os.fdopen(fd,"rb") as file:
        if not stat.S_ISREG(os.fstat(file.fileno()).st_mode):
            raise ValueError("Input must be a regular file")
        raw = file.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("Input exceeds 2 MiB")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs), sha256(raw).hexdigest()

def fields(value, keys):
    if not isinstance(value,dict) or set(value)!=set(keys.split()):
        raise ValueError("Unexpected record fields")

def word(value, pattern=r"[a-z0-9][a-z0-9_-]{0,63}"):
    if not isinstance(value,str) or not re.fullmatch(pattern,value):
        raise ValueError("Invalid identifier")
    return value

STATES={"pass":"Met","follow_up":"Needs follow-up","not_applicable":"Not applicable","unassessed":"Unassessed"}

def label(value, limit):
    if not isinstance(value,str) or not value.strip() or len(value)>limit:
        raise ValueError("Invalid label length")
    if any(unicodedata.category(c).startswith("C") for c in value):
        raise ValueError("Control or formatting characters are not allowed")
    return value

def reconcile(data):
    fields(data,"schema title checks outcomes")
    if type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("Expected schema 1")
    title=label(data["title"],100)
    if not isinstance(data["checks"],list) or not 1<=len(data["checks"])<=5000:
        raise ValueError("Expected 1 to 5000 checks")
    if not isinstance(data["outcomes"],list) or len(data["outcomes"])>5000:
        raise ValueError("Expected up to 5000 outcomes")
    checks={}
    for c in data["checks"]:
        fields(c,"id area label")
        uid=word(c["id"])
        if uid in checks:
            raise ValueError("Duplicate expected check")
        checks[uid]=(label(c["area"],64),label(c["label"],160))
    outcomes={}
    for e in data["outcomes"]:
        fields(e,"check state evidence")
        uid=word(e["check"])
        if uid not in checks or uid in outcomes:
            raise ValueError("Duplicate or unknown check outcome")
        state=e["state"]
        if state not in ("pass","follow_up","not_applicable"):
            raise ValueError("Unknown outcome state")
        outcomes[uid]=(state,word(e["evidence"]))
    rows=defaultdict(list)
    for uid,(area,name) in checks.items():
        state,ref=outcomes.get(uid,("unassessed",None))
        rows[area].append((uid,name,state,ref))
    return title, rows

def tally(rows):
    return Counter(row[2] for row in rows)

def cells(counts):
    return "".join(f"<td>{counts[key]}</td>" for key in STATES)

def render(title,groups,digest,summary_only):
    esc=escape(title)
    html=[f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{esc}</title>
<style>body{{font:1rem/1.5 system-ui,sans-serif;color:#172336;background:white;margin:2rem auto;max-width:72rem;padding:0 1rem}}table{{border-collapse:collapse;width:100%;margin:1rem 0 2rem}}caption{{text-align:left;font-weight:bold;margin-bottom:.4rem}}th,td{{border:1px solid #64748b;padding:.42rem;text-align:left;overflow-wrap:anywhere}}thead{{background:#e8eef7}}code{{overflow-wrap:anywhere}}@media print{{body{{margin:0}}tr{{break-inside:avoid}}}}</style>
</head><body><main><h1>{esc}</h1>
<p>BriefPage · Assessment briefing from recorded outcomes</p>
<h2>Coverage</h2><p>Unassessed means a planned check has no recorded outcome. Not applicable represents an explicit decision.</p>
<table><caption>Outcome count per assessment area</caption><thead><tr><th scope="col">Area</th>''']
    html.append("".join(f'<th scope="col">{name}</th>' for name in STATES.values()))
    html.append("</tr></thead><tbody>")
    aggregate=Counter()
    for group,rows in sorted(groups.items()):
        count=tally(rows)
        aggregate.update(count)
        html.append(f'<tr><th scope="row">{escape(group)}</th>{cells(count)}</tr>')
    html.append(f'</tbody><tfoot><tr><th scope="row">Total</th>{cells(aggregate)}</tr></tfoot></table>')
    if summary_only:
        html.append("<p>Summary view: check labels, check IDs and evidence IDs are omitted.</p>")
    else:
        html.append('<h2>Check details</h2>')
        for group,rows in sorted(groups.items()):
            html.append(f'<table><caption>{escape(group)}</caption><thead><tr><th scope="col">Check</th><th scope="col">Outcome</th><th scope="col">Evidence ID</th></tr></thead><tbody>')
            for uid,name,state,ref in sorted(rows):
                html.append(f'<tr><th scope="row">{escape(name)} <code>{uid}</code></th><td>{STATES[state]}</td><td>{ref or "None recorded"}</td></tr>')
            html.append("</tbody></table>")
    html.append(f'<h2>Record checksum</h2><p><code>SHA-256 {digest}</code></p></main><footer>Adam Joseph Rivers, CEO &amp; Founder, Synthicsoft Labs LLC</footer></body></html>')
    return "\n".join(html)+"\n"

def main():
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("packet",type=Path)
    p.add_argument("--summary-only",action="store_true")
    args=p.parse_args()
    try:
        packet,digest=read(args.packet)
        title,groups=reconcile(packet)
        page=render(title,groups,digest,args.summary_only)
    except (OSError,ValueError,RecursionError) as e:
        print("BriefPage input rejected: "+(str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    sys.stdout.buffer.write(page.encode("utf-8"))
    return 0

if __name__=="__main__":
    sys.exit(main())
