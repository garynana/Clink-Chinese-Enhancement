#!/usr/bin/env python3
"""Build and verify a Clink plugin release manifest. Network-free and reproducible."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
NAME = "local-chinese-candidate-enhance"
BUILD = ROOT / "build"
ASSET = BUILD / (NAME + ".clinkplugin")
PLATFORM = "ios"
REPO_PATTERN = r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def validate_plugin(data):
    plugin = json.loads(data)
    require(set(plugin) == {"id","name","icon","summary","version","author","enabled","source"},
            "Unexpected metadata or permissions in plugin")
    require(plugin["id"] == NAME, "Stable plugin id mismatch")
    require(plugin["enabled"] is False, "Plugin must be disabled in the package")
    require(len(data) < 66000, "Repository package must fit 66,000-byte limit")
    source = plugin["source"]
    require(len(source.encode("utf-8")) < 64000, "Source exceeds 64,000 bytes")
    require(len(source.splitlines()) < 1600, "Source exceeds 1,600 lines")
    for fragment in ("__", "exec(", "eval(", "open(", "compile("):
        require(fragment not in source, "Forbidden source fragment: " + fragment)
    tree = ast.parse(source)
    allowed_imports = {"json", "math", "random", "re", "sys", "time"}
    deny_calls = {"insert","backspace","delete_word","replace","move_cursor","copy","suggest",
                  "press","pick_suggestion","set_setting","claim","release","open_panel"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                require(alias.name in allowed_imports, "Unapproved import: " + alias.name)
        if isinstance(node, ast.ImportFrom):
            require(node.module in allowed_imports and node.level == 0, "Unapproved import")
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            require(node.func.id not in deny_calls, "Unapproved keyboard effect: " + node.func.id)
    hooks = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    require({"suggestions","on_field","on_suggestion","initial","settings"} <= hooks, "Missing expected hooks")
    return plugin

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def build(repo):
    require(re.fullmatch(REPO_PATTERN, repo), "Supply an owner/repository slug")
    BUILD.mkdir(exist_ok=True)
    env = dict(os.environ)
    env["CLINK_PLUGIN_OUTPUT"] = str(ASSET)
    subprocess.run([sys.executable, str(ROOT / "build.py")], check=True, cwd=ROOT, env=env)
    data = ASSET.read_bytes()
    plugin = validate_plugin(data)
    sha = digest(data)
    # Compatible with the official repository's content-addressed releases.
    tag = "plugins-" + digest(json.dumps([(ASSET.name,sha)], separators=(",",":")).encode())
    entry = {k: plugin[k] for k in ("id","name","version","icon","summary")}
    entry["asset"] = {"path":ASSET.name, "url":f"https://github.com/{repo}/releases/download/{tag}/{ASSET.name}",
                      "sha256":sha,"byteCount":len(data)}
    entry["platform"] = PLATFORM
    manifest = {"version":tag,"plugins":[entry]}
    (ROOT/"manifest.json").write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode())
    check(repo, manifest)
    env["CLINK_PLUGIN_FILE"] = str(ASSET)
    subprocess.run([sys.executable,"test_plugin.py"],check=True,cwd=ROOT,env=env)
    print("Manifest verified:",tag,"bytes",len(data),"sha256",sha)

def check(repo, manifest):
    item = manifest["plugins"][0]
    raw = ASSET.read_bytes()
    asset = item["asset"]
    require(item["id"] == NAME, "Manifest id mismatch")
    require(asset["path"] == ASSET.name, "Manifest path mismatch")
    require(asset["byteCount"] == len(raw), "Manifest byteCount mismatch")
    require(asset["sha256"] == digest(raw), "Manifest SHA-256 mismatch")
    require(item["platform"] == PLATFORM, "Wrong platform")
    expected_tag = "plugins-" + digest(json.dumps([(ASSET.name,digest(raw))],separators=(",",":")).encode())
    require(manifest["version"] == expected_tag, "Manifest tag mismatch")
    require(asset["url"] == f"https://github.com/{repo}/releases/download/{expected_tag}/{ASSET.name}",
            "Manifest asset URL must point at its own immutable release")
    validate_plugin(raw)

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository",default=os.environ.get("GITHUB_REPOSITORY"))
    args=parser.parse_args()
    if not args.repository:
        parser.error("--repository owner/name is required outside GitHub Actions")
    build(args.repository)
