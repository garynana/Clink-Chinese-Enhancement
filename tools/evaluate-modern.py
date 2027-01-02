#!/usr/bin/env python3
"""Offline synthetic holdout, compare exact plugin coverage to V0.8 baseline."""
from pathlib import Path
import json
BASE=Path(__file__).resolve().parents[1]
artifact=json.loads((BASE/"build/local-chinese-candidate-enhance.clinkplugin").read_text(encoding="utf8"))
ns={}
exec(artifact["source"],ns)
old={};orig=set();i=0
D=dict(zip("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999"))
for line in (BASE/"lexicon.tsv").read_text(encoding="utf8").splitlines():
    if not line.strip():continue
    p,ws=line.split("\t");p=p.replace(" ","")
    for w in ws.split("|"):
        old[(w,p)]=max(5000,14000-i*12);orig.add(w);i+=1
for line in (BASE/"aosp_subset.tsv").read_text(encoding="utf8").splitlines():
    if not line.strip() or line.startswith("#"):continue
    w,p,f=line.split("\t");old[(w,p)]=float(f)
weight={};codes={};pinyin={}
for (w,p),f in old.items():
    weight[w]=max(weight.get(w,0),f)
    codes.setdefault("".join(D[x] for x in p),set()).add(w)
    pinyin.setdefault(p,set()).add(w)
rank=lambda ws:sorted(ws,key=lambda w:(w not in orig,-weight[w],w))
state=ns["initial"]()
before=after=beforeq=afterq=size=0
for line in (BASE/"benchmarks/modern_blind_holdout.tsv").read_text(encoding="utf8").splitlines():
    if not line.strip():continue
    p,w=line.split("\t");p=p.replace(" ","");c="".join(D[x] for x in p);size+=1
    before+=w in rank(codes.get(c,set()))[:2]
    after+=w in ns["ranked"](ns["lookup_ids"](c),state,2)
    beforeq+=w in rank(pinyin.get(p,set()))[:1]
    afterq+=w in ns["ranked"](ns["lookup_ids"](c,p),state,1)
print(f"Independent offline synthetic holdout ({size} words), T9 top-two: {before} -> {after}; Pinyin first: {beforeq} -> {afterq}")
print("Plugin dictionary coverage only; not native UI or real-device accuracy.")
