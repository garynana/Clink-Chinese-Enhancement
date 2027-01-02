from pathlib import Path
import os,json,hashlib,re,math,sys,unicodedata,heapq,collections,tokenize,io
BASE=Path(__file__).parent
ALPHABET="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"
MAPPING=dict(zip("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999"))
OFFSET={}
for group in ("abc","def","ghi","jkl","mno","pqrs","tuv","wxyz"):
    for i,ch in enumerate(group): OFFSET[ch]=i
RAW_SHA="408700f28a56091fa07f3b849a0f134fbfc71e6b2ae9b3f52973a5b076f599ff"
SUBSET_HEADER='# Adapted subset of Android Open Source Project PinyinIME rawdict_utf16_65105_freq.txt; Copyright (c) 2009 The Android Open Source Project; Apache-2.0. Modified: selected rows, joined pinyin syllables without spaces, frequency-ranked index. Full license: licenses/AOSP-PinyinIME-NOTICE.txt. See AOSP-SOURCE.md.\n'
VERSION="0.10.0"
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
def make_payload(subset,modern=()):
    scores=original()
    for w,p,f in subset:
        # Use documented AOSP frequency for known readings; otherwise
        # preserve independently curated terms with moderate static weight.
        scores[(w,p)]=f
    legacy_scores=dict(scores)
    legacy_words={w for w,p in scores}
    original_words={w for w,p in original()}
    for w,p,f in modern:
        if (w,p) not in scores: scores[(w,p)]=f
    per_word={}
    for (w,p),f in scores.items(): per_word[w]=max(per_word.get(w,0),f)
    words=sorted(per_word,key=lambda w:(len(w),w))
    assert len(words)<4096
    ids={w:i for i,w in enumerate(words)}
    groups={}
    old_weight={}
    for (w,p),f in legacy_scores.items(): old_weight[w]=max(old_weight.get(w,0),f)
    for (w,p),f in scores.items():
        code="".join(MAPPING[ch] for ch in p)
        fp=fingerprint(p)
        tier=0 if w in original_words else (1 if w in legacy_words else 2)
        rank=(tier,-(old_weight[w] if w in legacy_words else per_word[w]),w)
        groups.setdefault(code,[]).append((rank,fp,ids[w]))
    codebook={code:"".join(fp+ident(i) for rank,fp,i in sorted(buckets)) for code,buckets in sorted(groups.items())}
    literal=lambda x:json.dumps(x,ensure_ascii=False,separators=(",",":"))
    # Ship the full upstream Apache license and attribution INSIDE the plugin
    # source, as well as the separate NOTICE; standalone imports retain it.
    notice=(BASE/"licenses"/"AOSP-PinyinIME-NOTICE.txt").read_text(encoding="utf8")
    source="# Adapted subset of Android Open Source Project PinyinIME rawdict_utf16_65105_freq.txt.\n# Original data Copyright (c) 2009 The Android Open Source Project. Changes: selected common words, normalized readings and packed index.\n# Source: https://android.googlesource.com/platform/packages/inputmethods/PinyinIME/+/d33f2e4bf1660146f1d9610f48975d66f638126c/jni/data/rawdict_utf16_65105_freq.txt\n"
    paragraphs=re.split(r"\n\s*\n",notice.strip())
    source+="\n".join("# "+" ".join(para.split()) for para in paragraphs)+"\n"
    source+="LEXICON_REVISION = "+literal(hashlib.sha256(literal(words).encode()).hexdigest()[:12])+"\n"
    source+="# Additional phonetic data: amzxyz / Rime Wanxiang (CC BY 4.0), adapted subset of jichu.dict.yaml. Source https://github.com/amzxyz/rime-wanxiang-data/blob/eec6c4d597d86b2eddf7df744e94e83a42921a6d/dicts/jichu.dict.yaml ; license https://creativecommons.org/licenses/by/4.0/ . Changes: selected short words, stripped tones, joined syllables and packed code index.\n"
    chars=collections.Counter("".join(words))
    marks="".join(chr(i) for i in range(33,127) if i not in [34,39,40,92,95])
    common="".join(c for c,n in sorted(chars.items(),key=lambda t:(-t[1],t[0]))[:len(marks)])
    enc=dict(zip(common,marks))
    word_groups={}
    for w in words:word_groups[len(w)]=word_groups.get(len(w),"")+"".join(enc.get(c,c) for c in w)
    source+="CHAR_CODE="+literal(marks[:len(common)])+"\nCHAR_DATA="+literal(common)+"\nCHAR_MAP={c:CHAR_DATA[i] for i,c in enumerate(CHAR_CODE)}\n"
    source+="WORD_GROUPS="+literal([[n,data] for n,data in sorted(word_groups.items())])+"\nWORDS=[]\nfor n,data in WORD_GROUPS:\n    for i in range(0,len(data),n):\n        WORDS.append(\"\".join([CHAR_MAP.get(c,c) for c in data[i:i+n]]))\n"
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
    core=(BASE/"plugin_core.py").read_text(encoding="utf-8-sig")
    # Whitespace-only compacting of generated core; readable source remains unchanged.
    lines=[]
    for line in core.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):continue
        indent=len(line)-len(line.lstrip(" "))
        lines.append(" "*(indent//2)+line[indent:])
    source+="\n"+"\n".join(lines)+"\n"
    package={"id":"local-chinese-candidate-enhance","name":"中文候选增强（实验）","icon":"text.bubble",
             "summary":"完整原生九键实码、同码候选及常用词频扩展（AOSP Apache-2.0 与万象 CC BY 4.0）。",
             "version":VERSION,"author":"Local Chinese Candidate Lab","enabled":False,"source":source}
    data=(json.dumps(package,ensure_ascii=False,indent=2)+"\n").encode("utf8")
    meta={"words":len(words),"readings":len(scores),"codes":len(codebook),"source":len(source.encode()),"package":len(data),
          "collision_codes":sum(len({i for _,_,i in b})>1 for b in groups.values()),"max_bucket":max(len({i for _,_,i in b}) for b in groups.values()),"modern_readings":len(modern)}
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
def load_modern():
    out=[]
    for line in (BASE/"wanxiang_subset.tsv").read_text(encoding="utf8").splitlines():
        if not line or line.startswith("#"):continue
        w,p,f=line.split("\t");out.append((w,p,int(f)))
    return out

WANXIANG_SHA="f6545706f2a108b40bafaaa26153985667794643d2654a00f68147c4c8177dcb"
def strip_tones(p):
    out=""
    for ch in unicodedata.normalize("NFD",p):
        if ch=="\u0308" and out.endswith("u"):out=out[:-1]+"v"
        elif unicodedata.combining(ch):continue
        else:out+=ch
    return out
def select_modern(subset):
    file=BASE/"wanxiang-jichu.dict.yaml"
    with file.open("rb") as f:
        sha=hashlib.file_digest(f,"sha256").hexdigest()
    assert sha==WANXIANG_SHA
    old=original()
    for w,p,f in subset:old[(w,p)]=f
    oldwords={w for w,p in old}
    occupied={}
    for w,p in old:
        c="".join(MAPPING[x] for x in p)
        occupied.setdefault(c,set()).add(w)
    # Stream deterministic top high-weight short terms. Do not use holdout during selection.
    pool=[]
    domains=[("应用","网络","账号","手机","电脑","程序","系统","视频","语音","文件","设备","直播","软件","消息","网页","充电","蓝牙","数据","平台","屏幕","链接","评论"),
             ("交通","火车","公交","地铁","旅行","机场","酒店","导航","车站","停车","票","路线","出门","路上"),
             ("工作","学校","会议","办公","请假","加班","学习","同事","同学","安排","文件","作业","报告","计划"),
             ("吃饭","饮料","外卖","餐厅","咖啡","奶茶","蔬菜","水果","早餐","晚餐","饭","餐","厨房"),
             ("快递","收货","物流","订单","付款","支付","退款","购买","商品","商店","优惠","价格","配送","发票"),
             ("医院","医生","药","健康","运动","休息","睡觉","天气","家里","房间","清洁","洗澡"),
             ("谢谢","不好意思","没关系","可以","没问题","打扰","辛苦","抱歉","麻烦","放心","等会","一起","祝","晚安","早上")]
    domain_pools=[[] for _ in domains]
    def keep(heap,item,cap):
        if len(heap)<cap:heapq.heappush(heap,item)
        elif item>heap[0]:heapq.heapreplace(heap,item)
    with file.open(encoding="utf8") as f:
        for line in f:
            a=line.rstrip("\n").split("\t")
            if len(a)!=3:continue
            w,raw,weight=a
            if w in oldwords or not re.fullmatch("[\u4e00-\u9fff]{2,4}",w):continue
            try:score=int(weight)
            except ValueError:continue
            syllables=raw.split()
            if len(syllables)!=len(w):continue
            p="".join(strip_tones(x) for x in syllables)
            if not re.fullmatch("[a-z]+",p) or not 4<=len(p)<=24:continue
            item=(score,w,p)
            keep(pool,item,20000)
            for i,terms in enumerate(domains):
                if any(t in w for t in terms):keep(domain_pools[i],item,2500)
    key=lambda x:(-x[0],x[1],x[2])
    glob=iter(sorted(pool,key=key));dps=[iter(sorted(p,key=key)) for p in domain_pools]
    candidates=[];used=set();rounds=0
    while len(candidates)<2000 and rounds<30000:
        # Alternate global frequency and round-robin ordinary life domains.
        source=glob if rounds%2==0 else dps[(rounds//2)%len(dps)]
        rounds+=1
        item=next(source,None)
        if item is None:continue
        score,w,p=item
        if w in used:continue
        c="".join(MAPPING[x] for x in p)
        if len(occupied.get(c,set()))>=2:continue
        # Each added word has a visible slot within its code's top two.
        candidates.append((w,p,score));used.add(w);occupied.setdefault(c,set()).add(w)
        if len(candidates)>=2000:break
    lo,hi=0,len(candidates)
    while lo<hi:
        mid=(lo+hi+1)//2
        _,_,m=make_payload(subset,candidates[:mid])
        if m["source"]<=SOURCE_BUDGET and m["package"]<=PACKAGE_BUDGET:lo=mid
        else:hi=mid-1
    selected=candidates[:lo]
    (BASE/"wanxiang_subset.tsv").write_text("# Adapted from Rime Wanxiang jichu.dict.yaml CC BY 4.0. Source amzxyz/rime-wanxiang-data eec6c4d597d86b2eddf7df744e94e83a42921a6d; selected short terms, stripped tones, joined readings.\n"+"".join(f"{w}\t{p}\t{f}\n" for w,p,f in selected),encoding="utf8")
    return selected
if "--select-from-raw" in sys.argv:
    subset,matched,new=choose();print("AOSP overlaps",matched,"additional readings",new)
subset=load_subset()
modern=select_modern(subset) if "--select-modern" in sys.argv else load_modern()
source,data,meta=make_payload(subset,modern)
assert meta["source"]<64000 and meta["package"]<66000
assert len(source.splitlines())<1600
assert all(x not in source for x in ["__","exec(","eval(","open(","compile("])
compile(source,"plugin.py","exec")
output=Path(os.environ.get("CLINK_PLUGIN_OUTPUT",str(BASE/("chinese-candidate-enhance-v"+VERSION+".clinkplugin"))))
output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(data)
(BASE/"plugin_generated.py").write_bytes(source.encode("utf8"))
print(json.dumps(meta,ensure_ascii=False),hashlib.sha256(data).hexdigest())
