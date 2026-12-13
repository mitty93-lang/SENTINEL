# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""Audit supplied classification records on a matched holdout."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from fractions import Fraction
import re
import stat
import sys
from pathlib import Path

CREDIT = "Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY"
MAX = 8 * 1024 * 1024
TOKEN = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.:-]{0,63}\Z")

def token(value):
    if not isinstance(value, str) or not TOKEN.fullmatch(value):
        raise ValueError("Invalid identifier")
    return value

def pairs(items):
    out = {}
    for key, value in items:
        if key in out:
            raise ValueError("Duplicate JSON key")
        out[key] = value
    return out

def read(path, limit=MAX):
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0))
    with os.fdopen(fd, "rb") as f:
        if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
            raise ValueError("Expected a regular input file")
        raw = f.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("Input exceeds byte limit")
    def no_constant(_):
        raise ValueError("Invalid JSON constant")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=no_constant), sha256(raw).hexdigest()

def record(data):
    if not isinstance(data, dict) or data.keys() != {"schema","model","holdout","rows"} or data["schema"] != 1 or type(data["schema"]) is not int:
        raise ValueError("Expected an evaluation record with schema 1")
    token(data["model"])
    holdout = data["holdout"]
    if not isinstance(holdout, str) or not re.fullmatch("[0-9a-f]{64}", holdout):
        raise ValueError("Expected lowercase SHA-256 holdout digest")
    rows = data["rows"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 50000:
        raise ValueError("Expected 1 to 50000 record rows")
    index = {}
    for row in rows:
        if not isinstance(row, list) or len(row) != 3:
            raise ValueError("Expected [sample_id, truth, prediction]")
        uid, truth, predicted = map(token, row)
        if uid in index:
            raise ValueError("Duplicate sample identifier")
        index[uid] = truth, predicted
    return index

def metric(rows, labels):
    truth, pred, correct = Counter(), Counter(), Counter()
    for a,b in rows.values():
        truth[a] += 1
        pred[b] += 1
        if a == b:
            correct[a] += 1
    return {k: {"support": truth[k], "correct": correct[k], "predicted": pred[k],
                "recall": Fraction(correct[k],truth[k]),
                "precision": Fraction(correct[k],pred[k]) if pred[k] else Fraction(0),
                "f1": Fraction(2*correct[k],truth[k]+pred[k])} for k in labels}

def decimal(x):
    return round(float(x), 8)

def compare(base, candidate, policy):
    a, b = record(base), record(candidate)
    if base["holdout"] != candidate["holdout"] or a.keys() != b.keys() or any(a[k][0] != b[k][0] for k in a):
        raise ValueError("Holdout digest, sample IDs or truth labels differ")
    if base["model"] == candidate["model"]:
        raise ValueError("Use separate model revision identifiers")
    labels = sorted({v[0] for v in a.values()})
    if len(labels) > 256:
        raise ValueError("Too many classes")
    allowed = set(labels)
    if any(v[1] not in allowed for rows in (a,b) for v in rows.values()):
        raise ValueError("Prediction class absent from labeled holdout")
    if not isinstance(policy, dict) or policy.keys() != {"max_macro_f1_drop_bp","max_class_recall_drop_bp","min_class_support"}:
        raise ValueError("Unexpected policy fields")
    for k in ("max_macro_f1_drop_bp","max_class_recall_drop_bp"):
        if type(policy[k]) is not int or not 0 <= policy[k] <= 10000:
            raise ValueError("Drop tolerance requires integer basis points (0–10000)")
    if type(policy["min_class_support"]) is not int or not 1 <= policy["min_class_support"] <= 50000:
        raise ValueError("Invalid minimum class support")
    am,bm = metric(a,labels),metric(b,labels)
    ma = sum(v["f1"] for v in am.values()) / len(labels)
    mb = sum(v["f1"] for v in bm.values()) / len(labels)
    flags = []
    if (ma-mb)*10000 > policy["max_macro_f1_drop_bp"]:
        flags.append({"code":"macro_f1_regression"})
    classes = []
    for k in labels:
        if am[k]["support"] < policy["min_class_support"]:
            flags.append({"code":"low_class_support","class":k})
        drop = (am[k]["recall"]-bm[k]["recall"])*10000
        if drop > policy["max_class_recall_drop_bp"]:
            flags.append({"code":"class_recall_regression","class":k})
        render = lambda m: {n:decimal(v) if isinstance(v,Fraction) else v for n,v in m.items()}
        classes.append({"class": k, "baseline": render(am[k]), "candidate": render(bm[k]),
                        "recall_change_bp":decimal(-drop)})
    changes = Counter(("gained" if a[k][1]!=a[k][0] else "lost") for k in a
                      if (a[k][1]==a[k][0]) != (b[k][1]==b[k][0]))
    return {"schema":1,"status":"review" if flags else "pass","holdout":base["holdout"],
            "models": {"baseline":base["model"],"candidate":candidate["model"]},
            "n":len(a),"classes":classes,"paired_correctness":{"gained":changes["gained"],"lost":changes["lost"]},
            "macro_f1":{"baseline":decimal(ma),"candidate":decimal(mb),"change_bp":decimal((mb-ma)*10000)},
            "findings":flags,"policy":policy}

def main():
    print(CREDIT, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline","candidate","policy"):
        p.add_argument(arg,type=Path)
    args = p.parse_args()
    try:
        a, ah = read(args.baseline)
        b, bh = read(args.candidate)
        policy, ph = read(args.policy, 16384)
        result = compare(a,b,policy)
    except (OSError,ValueError,RecursionError) as e:
        print("EvalScribe input rejected: " + (str(e) if type(e) is ValueError else type(e).__name__),file=sys.stderr)
        return 2
    result["input_sha256"] = dict(baseline=ah,candidate=bh,policy=ph)
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if result["findings"] else 0
if __name__ == "__main__":
    sys.exit(main())
