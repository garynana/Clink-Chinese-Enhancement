from pathlib import Path
import json, re, hashlib, os
BASE=Path(__file__).parent
lexicon = (BASE/"lexicon.tsv").read_text(encoding="utf-8-sig")
core=(BASE/"plugin_core.py").read_text(encoding="utf-8-sig")
digits=dict(zip("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999"))
words=[]; word_ids={}; pinyin={}; t9={}
for line in lexicon.splitlines():
    if not line.strip(): continue
    p, raw = line.split("\t",1)
    p=p.replace(" ","")
    assert re.fullmatch("[a-z]+",p), (p,raw)
    for word in raw.split("|"):
        assert re.fullmatch("[\u4e00-\u9fff]+",word), word
        if word not in word_ids:
            word_ids[word]=len(words); words.append(word)
        idx=word_ids[word]
        for mapping,key in [(pinyin,p),(t9,"".join(digits[c] for c in p))]:
            if idx not in mapping.setdefault(key,[]): mapping[key].append(idx)
next_words={
    "我觉得":"可以","我想":"问一下","我已经":"收到了","我还":"没有","我正在":"处理",
    "你可以":"试一下","如果":"可以","目前":"还没有","这个":"问题","这个版本":"已经完成",
    "后续":"再确认","请你":"看一下","新版本":"更新","谢谢":"你","真的":"不错",
    "已经":"完成","明天":"上午","今天":"晚上","项目":"进度","客户":"反馈","审核":"通过",
    "词库":"优化","候选":"联想","输入法":"设置","测试":"结果","发现":"问题","帮我":"确认一下",
    "没有":"问题","麻烦":"你了","更新":"一下","优化":"一下","确认":"一下","处理":"一下"
}
def literal(obj): return json.dumps(obj,ensure_ascii=False,separators=(",",":"))
source="# Generated lexicon data; edit lexicon.tsv and rebuild.\n"
for name,obj in [("WORDS",words),("WORD_IDS",word_ids),("PINYIN",pinyin),("T9",t9),("NEXT_WORDS",next_words)]:
    source+=name+" = "+literal(obj)+"\n"
source+="\n"+core
package={
 "id":"local-chinese-candidate-enhance","name":"中文候选增强（实验）",
 "icon":"text.bubble","summary":"补充精确拼音候选、九键数字对照及可选联想，不替换原生引擎。",
 "version":"0.6.0","author":"Local Chinese Candidate Lab","enabled":False,"source":source}
out=Path(os.environ.get("CLINK_PLUGIN_OUTPUT", str(BASE / ("chinese-candidate-enhance-v" + package["version"] + ".clinkplugin"))))
payload=json.dumps(package,ensure_ascii=False,indent=2)
assert len(source.encode())<64000, len(source.encode())
assert len(source.splitlines())<1600
assert len(payload.encode())<66000, len(payload.encode())
assert all(x not in source for x in ["__","exec(","eval(","open(","compile("])
compile(source,str(out),"exec")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_bytes((payload+"\n").encode("utf-8"))
(BASE/"plugin_generated.py").write_bytes(source.encode("utf-8"))
print(f"WORDS={len(words)} PINYIN={len(pinyin)} T9={len(t9)}")
print(f"source={len(source.encode())} bytes; package={out.stat().st_size} bytes; SHA256={hashlib.sha256(out.read_bytes()).hexdigest()}")
