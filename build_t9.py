from pathlib import Path
import json, re, hashlib, os
BASE=Path(__file__).parent
PLUGIN_ID="local-zh9-lab"
VERSION="0.1.0"
mapping=dict(zip("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999"))
table={}; all_words=set()
# Curated zh9 entries appear first to establish a lightweight hand-ranked order;
# both TSV files are independently written, no copied external dictionary.
for path in (BASE/"t9_lexicon.tsv",BASE/"lexicon.tsv"):
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if not line.strip(): continue
        p,raw=line.split("\t",1)
        p=p.replace(" ","")
        assert re.fullmatch("[a-z]+",p),(p,raw)
        digit="".join(mapping[c] for c in p)
        for word in raw.split("|"):
            assert re.fullmatch("[\u4e00-\u9fff]+",word),word
            bucket=table.setdefault(digit,[])
            if word not in bucket: bucket.append(word)
            all_words.add(word)
next_words={"我觉得":"可以","我已经":"收到了","我正在":"处理","你可以":"试一下",
            "这个":"问题","项目":"进度","客户":"反馈","审核":"通过","输入法":"设置",
            "帮我":"确认一下","谢谢":"你","今天":"晚上","明天":"上午","没有":"问题",
            "更新":"一下","优化":"一下","确认":"一下","处理":"一下","天气":"很好"}
source=("# Generated from independently curated TSV files.\nDICT = "+
        json.dumps(table,ensure_ascii=False,separators=(",",":"))+"\nNEXT = "+
        json.dumps(next_words,ensure_ascii=False,separators=(",",":"))+"\n\n"+
        (BASE/"t9_core.py").read_text(encoding="utf-8-sig"))
package={"id":PLUGIN_ID,"name":"三列九键 · 独立候选（实验）","icon":"keyboard",
         "summary":"三列九宫格与独立中文候选，非原生T9，需单独启用与布局校准。",
         "version":VERSION,"author":"Local Chinese Candidate Lab","enabled":False,"source":source}
output=Path(os.environ.get("CLINK_T9_OUTPUT",str(BASE/(PLUGIN_ID+"-v"+VERSION+".clinkplugin"))))
data=(json.dumps(package,ensure_ascii=False,indent=2)+"\n").encode("utf-8")
assert len(source.encode("utf-8"))<64000
assert len(source.splitlines())<1600
assert len(data)<66000
assert all(t not in source for t in ["__","exec(","eval(","open(","compile("])
compile(source,str(output),"exec")
output.parent.mkdir(parents=True,exist_ok=True)
output.write_bytes(data)
print(f"ZH9={len(all_words)} words, {len(table)} digit readings, source={len(source.encode())} bytes, package={len(data)} bytes SHA256={hashlib.sha256(data).hexdigest()}")
