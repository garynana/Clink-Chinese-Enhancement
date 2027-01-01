#!/usr/bin/env python3
"""Build and verify all Clink plugin releases, network-free and reproducible."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
BUILD=ROOT/"build"
PLATFORM="ios"
SPECS={
 "local-chinese-candidate-enhance":("build.py","CLINK_PLUGIN_OUTPUT","test_plugin.py","CLINK_PLUGIN_FILE"),
 "local-zh9-lab":("build_t9.py","CLINK_T9_OUTPUT","test_t9.py","CLINK_T9_FILE"),
}
REPO_PATTERN=r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
LEGACY_SHA="628ccffc205f124f0453d8057e658743c2e8cd5c863f34c6cf8e2998a612ea3e"

def require(ok,message):
    if not ok: raise ValueError(message)

def digest(data): return hashlib.sha256(data).hexdigest()

def validate_plugin(name,data):
    plugin=json.loads(data)
    require(set(plugin)=={"id","name","icon","summary","version","author","enabled","source"},
            "Unexpected metadata or permissions in plugin")
    require(plugin["id"]==name,"Stable plugin id mismatch")
    require(plugin["enabled"] is False,"Plugin must be disabled in the package")
    require(len(data)<66000,"Repository package must fit 66,000-byte limit")
    source=plugin["source"]
    require(len(source.encode("utf-8"))<64000,"Source exceeds 64,000 bytes")
    require(len(source.splitlines())<1600,"Source exceeds 1,600 lines")
    for fragment in ("__","exec(","eval(","open(","compile("):
        require(fragment not in source,"Forbidden source fragment: "+fragment)
    tree=ast.parse(source)
    allowed_imports={"json","math","random","re","sys","time"}
    deny_calls={"insert","backspace","delete_word","move_cursor","copy","suggest",
                "press","pick_suggestion","set_setting","claim","release","open_panel"}
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):
            for alias in node.names:
                require(alias.name in allowed_imports,"Unapproved import: "+alias.name)
        if isinstance(node,ast.ImportFrom):
            require(node.module in allowed_imports and node.level==0,"Unapproved import")
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name):
            require(node.func.id not in deny_calls,"Unapproved keyboard effect: "+node.func.id)
    hooks={n.name:n for n in tree.body if isinstance(n,ast.FunctionDef)}
    require({"suggestions","on_field","initial","settings"}<=set(hooks),"Missing expected hooks")
    replaces=[n for n in ast.walk(tree) if isinstance(n,ast.Call)
              and isinstance(n.func,ast.Name) and n.func.id=="replace"]
    if name=="local-zh9-lab":
        require({"layouts","on_key","correct"}<=set(hooks),"Missing dedicated zh9 hooks")
        require(len(replaces)==1 and replaces[0] in list(ast.walk(hooks["on_key"])),
                "Only one grouped-key folding operation is permitted")
    else:
        require(not replaces,"Legacy plugin must not mutate text")
        if plugin["version"]=="0.1.0":
            require(digest(data)==LEGACY_SHA,"Previously released 0.1.0 bytes changed")
    return plugin

def build(repo):
    require(re.fullmatch(REPO_PATTERN,repo),"Supply an owner/repository slug")
    BUILD.mkdir(exist_ok=True)
    assets=[]
    for name,spec in sorted(SPECS.items()):
        script,output_var,test,test_var=spec
        path=BUILD/(name+".clinkplugin")
        env=dict(os.environ)
        env[output_var]=str(path)
        subprocess.run([sys.executable,str(ROOT/script)],check=True,cwd=ROOT,env=env)
        data=path.read_bytes()
        plugin=validate_plugin(name,data)
        env[test_var]=str(path)
        subprocess.run([sys.executable,test],check=True,cwd=ROOT,env=env)
        assets.append((path,plugin,digest(data),len(data)))
    tag="plugins-"+digest(json.dumps([(p.name,sha) for p,_,sha,_ in assets],separators=(",",":")).encode())
    entries=[]
    for path,plugin,sha,length in assets:
        entry={k:plugin[k] for k in ("id","name","version","icon","summary")}
        entry["asset"]={"path":path.name,"url":f"https://github.com/{repo}/releases/download/{tag}/{path.name}",
                        "sha256":sha,"byteCount":length}
        entry["platform"]=PLATFORM
        entries.append(entry)
    manifest={"version":tag,"plugins":entries}
    (ROOT/"manifest.json").write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode())
    check(repo,manifest)
    print("Manifest verified:",tag)
    for entry in entries: print(entry["id"],entry["asset"]["byteCount"],entry["asset"]["sha256"])

def check(repo,manifest):
    entries=manifest["plugins"]
    require(sorted(e["id"] for e in entries)==sorted(SPECS),"Manifest plugin set mismatch")
    pairs=[]
    for item in entries:
        path=BUILD/(item["id"]+".clinkplugin")
        raw=path.read_bytes(); asset=item["asset"]
        require(asset["path"]==path.name,"Manifest path mismatch")
        require(asset["byteCount"]==len(raw),"Manifest byteCount mismatch")
        require(asset["sha256"]==digest(raw),"Manifest SHA-256 mismatch")
        require(item["platform"]==PLATFORM,"Wrong platform")
        require(asset["url"]==f"https://github.com/{repo}/releases/download/{manifest['version']}/{path.name}",
                "Manifest asset URL must point at its own immutable release")
        validate_plugin(item["id"],raw)
        pairs.append((path.name,digest(raw)))
    tag="plugins-"+digest(json.dumps(sorted(pairs),separators=(",",":")).encode())
    require(manifest["version"]==tag,"Manifest tag mismatch")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository",default=os.environ.get("GITHUB_REPOSITORY"))
    args=parser.parse_args()
    if not args.repository: parser.error("--repository owner/name is required outside GitHub Actions")
    build(args.repository)
