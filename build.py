from pathlib import Path
import os,json,hashlib,re,math,sys
BASE=Path(__file__).parent
ALPHABET="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
MAPPING=dict(zip("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999"))
OFFSET={}
for group in ("abc","def","ghi","jkl","mno","pqrs","tuv","wxyz"):
    for i,ch in enumerate(group): OFFSET[ch]=i
RAW_SHA="408700f28a56091fa07f3b849a0f134fbfc71e6b2ae9b3f52973a5b076f599ff"
SUBSET_HEADER='# Adapted subset of Android Open Source Project PinyinIME rawdict_utf16_65105_freq.txt; Copyright (c) 2009 The Android Open Source Project; Apache-2.0. Modified: selected rows, joined pinyin syllables without spaces, frequency-ranked index. Full license: licenses/AOSP-PinyinIME-NOTICE.txt. See AOSP-SOURCE.md.\n'
VERSION="0.8.0"
PACKAGE_BUDGET=65500
SOURCE_BUDGET=63000
def original():
    entries={}
    i=0
    for line in (BASE/"lexicon.tsv").read_text(encoding="utf-8-sig").splitlines():
        if not line.strip(): continue
        p,raw=line.split("\t",1);p=p.replace(" ","")
        for word in raw.split("|"):
            entries[(word,p)]=max(5000,14000-i*12);i+=1
    return entries
def official():
    raw=(BASE/"rawdict_utf16_65105_freq.txt").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==RAW_SHA,"AOSP snapshot mismatch"
    entries={}
    # Original AOSP parser documents column 3 as GBK flag; flag 0
    # corresponds to its restricted-character path. Focus 2-4 Hanzi words.
    boilerplate={"回复日期","发表时间","浏览次数","点击次数","回复时间","查看帖子","注册时间","主题帖","发帖数"}
    for line in raw.decode("utf16").splitlines():
        fields=line.split()
        if len(fields)<4: continue
        w,fs,flag,*ps=fields
        try: f=float(fs)
        except ValueError: continue
        if flag!="0" or not math.isfinite(f) or f<=0: continue
        if not re.fullmatch("[\u4e00-\u9fff]{2,4}",w) or w in boilerplate: continue
        if len(ps)!=len(w) or not all(re.fullmatch("[a-z]+",p) for p in ps): continue
        p="".join(ps)
        entries[(w,p)]=max(entries.get((w,p),0),f)
    return entries
def fingerprint(reading):
    chunks=[]
    for i in range(0,len(reading),3):
        acc=0
        group=reading[i:i+3]
        for ch in group: acc=acc*4+OFFSET[ch]
        acc*=4**(3-len(group))
        chunks.append(ALPHABET[acc])
    return "".join(chunks)
def ident(i):
    assert 0<=i<4096
    return ALPHABET[i//64]+ALPHABET[i%64]
NEXT_WORDS={
    "我觉得":"可以","我想":"问一下","我已经":"收到了","我还":"没有","我正在":"处理",
    "你可以":"试一下","如果":"可以","目前":"还没有","这个":"问题","这个版本":"已经完成",
    "后续":"再确认","请你":"看一下","新版本":"更新","谢谢":"你","真的":"不错",
    "已经":"完成","明天":"上午","今天":"晚上","项目":"进度","客户":"反馈","审核":"通过",
    "词库":"优化","候选":"联想","输入法":"设置","测试":"结果","发现":"问题","帮我":"确认一下",
    "没有":"问题","麻烦":"你了","更新":"一下","优化":"一下","确认":"一下","处理":"一下",
    "天气":"很好","一起":"吃饭","早点":"休息","到了":"告诉我","下班":"回家",
    "我们":"一起","等我":"一下","回家":"了吗","我在":"路上","联系":"一下",
    "最近":"怎么样","工作":"顺利","生日":"快乐","生活":"愉快","有空":"联系","给个":"建议","完成":"交易"
}
def make_payload(subset):
    scores=original()
    for w,p,f in subset:
        # Use documented AOSP frequency for known readings; otherwise
        # preserve independently curated terms with moderate static weight.
        scores[(w,p)]=f
    per_word={}
    for (w,p),f in scores.items(): per_word[w]=max(per_word.get(w,0),f)
    words=sorted(per_word,key=lambda w:(-per_word[w],w))
    assert len(words)<4096
    ids={w:i for i,w in enumerate(words)}
    groups={}
    for (w,p),f in scores.items():
        code="".join(MAPPING[ch] for ch in p)
        fp=fingerprint(p)
        groups.setdefault(code,{}).setdefault(fp,set()).add(ids[w])
    codebook={code:"|".join(fp+"".join(ident(i) for i in sorted(indices)) for fp,indices in sorted(buckets.items())) for code,buckets in sorted(groups.items())}
    literal=lambda x:json.dumps(x,ensure_ascii=False,separators=(",",":"))
    # Ship the full upstream Apache license and attribution INSIDE the plugin
    # source, as well as the separate NOTICE; standalone imports retain it.
    notice=(BASE/"licenses"/"AOSP-PinyinIME-NOTICE.txt").read_text(encoding="utf8")
    source="# Adapted subset of Android Open Source Project PinyinIME rawdict_utf16_65105_freq.txt.\n# Original data Copyright (c) 2009 The Android Open Source Project. Changes: selected common words, normalized readings and packed index.\n# Source: https://android.googlesource.com/platform/packages/inputmethods/PinyinIME/+/d33f2e4bf1660146f1d9610f48975d66f638126c/jni/data/rawdict_utf16_65105_freq.txt\n"
    paragraphs=re.split(r"\n\s*\n",notice.strip())
    source+="\n".join("# "+" ".join(para.split()) for para in paragraphs)+"\n"
    source+="LEXICON_REVISION = "+literal(hashlib.sha256(literal(words).encode()).hexdigest()[:12])+"\n"
    source+="WORDS = "+literal("|".join(words))+".split(\"|\")\n"
    original_words={w for w,p in original()}
    source+="LEGACY = "+literal("".join("Y" if w in original_words else "N" for w in words))+"\n"
    source+="ID_ALPHABET = "+literal(ALPHABET)+"\n"
    source+="ID_VALUE = "+literal({c:i for i,c in enumerate(ALPHABET)})+"\n"
    source+="LETTER_OFFSET = "+literal(OFFSET)+"\n"
    def pack_code(code):
        return "".join(ALPHABET[(int(code[i])-2)*8+int(code[i+1])-2] if i+1<len(code) else "~"+code[i] for i in range(0,len(code),2))
    packed={pack_code(code):value for code,value in codebook.items()}
    assert len(packed)==len(codebook)
    source+="DIGIT_VALUE = "+literal({str(i):i-2 for i in range(2,10)})+"\n"
    shards={}
    for key,value in packed.items():
        shards[key[0]]=shards.get(key[0],"")+"!"+key[1:]+":"+value
    source+="CODEBOOK = "+literal(shards)+"\n"
    source+="NEXT_WORDS = "+literal(NEXT_WORDS)+"\n"
    source+="\n"+(BASE/"plugin_core.py").read_text(encoding="utf-8-sig")
    package={"id":"local-chinese-candidate-enhance","name":"中文候选增强（实验）","icon":"text.bubble",
             "summary":"完整原生九键实码、同码候选及常用词频扩展（AOSP Apache-2.0 数据子集）。",
             "version":VERSION,"author":"Local Chinese Candidate Lab","enabled":False,"source":source}
    data=(json.dumps(package,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    meta={"words":len(words),"readings":len(scores),"codes":len(codebook),"source":len(source.encode()),"package":len(data),
          "collision_codes":sum(sum(len(v) for v in b.values())>1 for b in groups.values()),"max_bucket":max(sum(len(v) for v in b.values()) for b in groups.values())}
    return source,data,meta
def choose():
    aosp=official();old=original()
    matched=[(w,p,f) for (w,p),f in aosp.items() if (w,p) in old]
    rest=sorted(((w,p,f) for (w,p),f in aosp.items() if (w,p) not in old),key=lambda x:(-x[2],x[0],x[1]))
    if len(rest)>1000:rest=rest[:1000]
    lo,hi=0,len(rest)
    while lo<hi:
        mid=(lo+hi+1)//2
        _,_,m=make_payload(matched+rest[:mid])
        if m["package"]<=PACKAGE_BUDGET and m["source"]<=SOURCE_BUDGET:lo=mid
        else:hi=mid-1
    subset=matched+rest[:lo]
    (BASE/"aosp_subset.tsv").write_bytes((SUBSET_HEADER+"".join(f"{w}\t{p}\t{f:.12g}\n" for w,p,f in subset)).encode("utf8"))
    return subset,len(matched),lo
def load_subset():
    out=[]
    for line in (BASE/"aosp_subset.tsv").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"): continue
        w,p,f=line.split("\t");out.append((w,p,float(f)))
    return out
if "--select-from-raw" in sys.argv:
    subset,matched,new=choose();print("AOSP overlaps",matched,"additional readings",new)
subset=load_subset()
source,data,meta=make_payload(subset)
assert meta["source"]<64000 and meta["package"]<66000
assert len(source.splitlines())<1600
assert all(x not in source for x in ["__","exec(","eval(","open(","compile("])
compile(source,"plugin.py","exec")
output=Path(os.environ.get("CLINK_PLUGIN_OUTPUT",str(BASE/("chinese-candidate-enhance-v"+VERSION+".clinkplugin"))))
output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(data)
(BASE/"plugin_generated.py").write_bytes(source.encode("utf8"))
print(json.dumps(meta,ensure_ascii=False),hashlib.sha256(data).hexdigest())
