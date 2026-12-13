# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
"""RuleLoom: offline static validation of standalone defensive Sigma detections."""
import argparse
import fnmatch
import hashlib
import json
import re
import sys
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
NAME=re.compile(r"[A-Za-z_][A-Za-z0-9_-]*\Z",re.ASCII)
TOKEN=re.compile(r"[a-zA-Z_][a-zA-Z0-9_*-]*|[0-9]+|[()*]")
RESERVED={"and","or","not","of","them","all"}


class RuleError(ValueError):
    pass


def load(raw):
    import yaml

    class Loader(yaml.SafeLoader):
        pass

    def unique(loader,node):
        out={}
        for k,v in node.value:
            key=loader.construct_object(k)
            if not isinstance(key,str) or key in out:
                raise RuleError("Mapping keys must be distinct strings")
            out[key]=loader.construct_object(v)
        return out

    Loader.add_constructor("tag:yaml.org,2002:map",unique)
    try:
        src=raw.decode("utf-8-sig")
        depth=count=0
        for ev in yaml.parse(src,Loader=Loader):
            count+=1
            if count>24000:
                raise RuleError("YAML event limit exceeded")
            if isinstance(ev,yaml.events.AliasEvent) or getattr(ev,"anchor",None):
                raise RuleError("YAML anchors and aliases are not in the accepted profile")
            if isinstance(ev,(yaml.events.MappingStartEvent,yaml.events.SequenceStartEvent)):
                depth+=1
                if depth>32:
                    raise RuleError("YAML nesting limit exceeded")
            if isinstance(ev,(yaml.events.MappingEndEvent,yaml.events.SequenceEndEvent)):
                depth-=1
        return yaml.load(src,Loader)
    except UnicodeError as e:
        raise RuleError("Expected UTF-8 YAML") from e
    except yaml.YAMLError as e:
        mark=getattr(e,"problem_mark",None)
        loc="" if mark is None else f" at line {mark.line+1}, column {mark.column+1}"
        raise RuleError("Invalid YAML"+loc) from e


class Condition:
    def __init__(self,source,names):
        if not isinstance(source,str) or not source.strip() or len(source)>4096:
            raise RuleError("Expected a nonempty condition up to 4096 characters")
        self.t=[];pos=0
        while pos<len(source):
            if source[pos] in " \t\n\r":
                pos+=1;continue
            m=TOKEN.match(source,pos)
            if not m:
                raise RuleError(f"Invalid condition token at character {pos+1}")
            self.t.append(m.group());pos=m.end()
        if len(self.t)>256:
            raise RuleError("Condition token limit exceeded")
        self.index=0;self.names=names;self.used=set()

    def peek(self):
        return self.t[self.index] if self.index<len(self.t) else None

    def pop(self):
        v=self.peek()
        if v is None:
            raise RuleError("Unexpected end of condition")
        self.index+=1
        return v

    def take(self,t):
        if self.peek()==t:
            self.index+=1
            return True
        return False

    def expression(self):
        self.term()
        while self.take("or"):
            self.term()

    def term(self):
        self.factor()
        while self.take("and"):
            self.factor()

    def factor(self):
        if self.take("not"):
            self.factor();return
        if self.take("("):
            self.expression()
            if not self.take(")"):
                raise RuleError("Missing closing parenthesis")
            return
        tok=self.pop()
        if tok=="all" or tok.isdigit():
            if not self.take("of"):
                raise RuleError("Expected of after condition count")
            pattern=self.pop()
            if pattern=="them":
                matches={x for x in self.names if not x.startswith("_")}
            elif "*" in pattern:
                matches={x for x in self.names if fnmatch.fnmatchcase(x,pattern)}
            elif pattern in self.names:
                matches={pattern}
            else:
                matches=set()
            if not matches:
                raise RuleError("Condition group matches no selection")
            if tok!="all" and not 1<=int(tok)<=len(matches):
                raise RuleError("Condition group count exceeds its selections or is zero")
            self.used.update(matches);return
        if tok not in self.names:
            raise RuleError("Condition references an unknown or reserved selection")
        self.used.add(tok)

    def check(self):
        self.expression()
        if self.peek() is not None:
            raise RuleError("Unexpected trailing condition token")
        return self.used


def check(data):
    if not isinstance(data,dict) or "correlation" in data or "filter" in data:
        raise RuleError("Expected one standalone detection rule")
    title=data.get("title")
    if not isinstance(title,str) or not title.strip():
        raise RuleError("Rule title must be a nonempty string")
    log=data.get("logsource")
    if (not isinstance(log,dict) or not any(isinstance(log.get(k),str) and log[k].strip() for k in ("category","product","service"))):
        raise RuleError("Logsource must declare category, product, or service")
    det=data.get("detection")
    if not isinstance(det,dict) or "condition" not in det:
        raise RuleError("Expected detection mapping with condition")
    names=set(det)-{"condition"}
    if not names or any(not NAME.fullmatch(x) or x in RESERVED for x in names):
        raise RuleError("Invalid or reserved selection identifier")
    if len(names)>100:
        raise RuleError("Selection limit exceeded")
    def scalar(v):
        return v is None or type(v) in (str,int,float,bool)
    def mapping(v):
        return bool(v) and all(isinstance(k,str) and k.strip() and
            (scalar(item) or (isinstance(item,list) and item and all(scalar(i) for i in item))) for k,item in v.items())
    for key in sorted(names):
        val=det[key]
        if isinstance(val,dict) and mapping(val):
            continue
        if isinstance(val,list) and val and (all(isinstance(x,str) for x in val) or
                all(isinstance(x,dict) and mapping(x) for x in val)):
            continue
        raise RuleError(f"Invalid selection shape for {key}")
    src=det["condition"]
    clauses=src if isinstance(src,list) else [src]
    if not 1<=len(clauses)<=16:
        raise RuleError("Expected 1–16 condition expressions")
    used=set()
    for s in clauses:
        used.update(Condition(s,names).check())
    return dict(selections=len(names),conditions=len(clauses),unused_selections=sorted(names-used))


def inspect(path):
    if path.is_symlink() or not path.is_file():
        return {"file":str(path),"valid":False,"error":"Input is not a regular non-symlink file"}
    r={"file":str(path),"valid":False}
    try:
        with path.open("rb") as f:
            raw=f.read(262145)
        if len(raw)>262144:
            raise RuleError("Input exceeds 256 KiB")
        r["sha256"]=hashlib.sha256(raw).hexdigest()
        r.update(check(load(raw)),valid=True)
    except (ValueError,OSError) as exc:
        r["error"]=str(exc)
    return r


def main(argv=None):
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",type=Path,nargs="+")
    p.add_argument("--strict-unused",action="store_true")
    args=p.parse_args(argv)
    if len(args.files)>1000:
        p.error("Pass at most 1000 rule files per invocation")
    try:
        import yaml
    except ImportError:
        p.exit(2,"Install requirements.txt to parse YAML\n")
    r=[inspect(path) for path in args.files]
    n=sum(x["valid"] and not (args.strict_unused and x["unused_selections"]) for x in r)
    print(json.dumps({"schema":"sentinel.ruleloom.v1","attribution":ATTR,"passed":n,
                      "failed":len(r)-n,"rules":r},sort_keys=True,ensure_ascii=True))
    return 0 if n==len(r) else 1


if __name__=="__main__":
    sys.exit(main())
