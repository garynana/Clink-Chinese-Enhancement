# Clink Chinese candidate booster. No text rewriting, no network, no raw-input log.

DIGIT_MAP = {"a":"2","b":"2","c":"2","d":"3","e":"3","f":"3","g":"4","h":"4","i":"4","j":"5","k":"5","l":"5","m":"6","n":"6","o":"6","p":"7","q":"7","r":"7","s":"7","t":"8","u":"8","v":"8","w":"9","x":"9","y":"9","z":"9"}
GROUP_MAP = {"abc":"2","def":"3","ghi":"4","jkl":"5","mno":"6","pqrs":"7","tuv":"8","wxyz":"9"}

def fresh_counts():
    return {"calls":0,"latin":0,"digits":0,"empty":0,"other":0,"hits":0,"choices":0,
            "remap":0,"remap_hits":0,"group_keys":0,"digit_keys":0,"single_keys":0,"other_keys":0,
            "capture_hits":0,"layout_blocked":0,"plane_blocked":0,
            "capture_tries":0,"queued":0,"max_pending":0,"key_disarmed":0,"key_guard":0,
            "field_events":0,"word_events":0,"suggestion_events":0,"backspace_events":0,
            "close_events":0,"language_events":0,"pending_clears":0,"source_changes":0,
            "empty_with_pending":0,"latin_with_pending":0,"short_readings":0,
            "key_in":0,"sg_in":0,"field_denied":0,"lang_denied":0,"lang_error":0,"lang_variant":0,
            "disabled":0,"t9_off":0,"field_default":0,"field_search":0,"field_other":0,"known_special":0,"unknown_field":0}

def initial():
    return {"enabled":False,"t9":False,"context_hint":False,"learn":False,"diagnostics":False,
            "field_kind":"","learned":{},"lexicon_revision":LEXICON_REVISION,"bound_native":"","pending":"","pending_layout":"",
            "pending_source":"","pending_valid":False,"counts":fresh_counts()}

def current_layout():
    try:
        return str(setting("layout"))
    except:
        return ""

def layout_excluded(ident):
    low = ident.lower().replace("-","").replace("_","").replace(" ","")
    if not low or low in ["none","default","system","zh","zhhans","zhcn","chinese","simplifiedchinese"]:
        return True
    for bad in ["qwerty","azerty","dvorak","colemak","fullpinyin","shuangpin","xiaohe","multitap","custom","z9lab","plugin","traditional"]:
        if bad in low:
            return True
    return False

def known_native_t9(ident):
    if layout_excluded(ident):
        return False
    low = ident.lower().replace("-","").replace("_","").replace(" ","")
    lang = "pinyin" in low or "chinese" in low or "zh" in low
    keypad = "12key" in low or "9key" in low or "t9" in low or "pinyin12" in low or "pinyin9" in low
    return lang and keypad

def native_layout_active(state):
    ident = current_layout()
    if layout_excluded(ident):
        return False
    return known_native_t9(ident) or ident == state.get("bound_native","")

def reset_pending(state,valid):
    if state.get("pending",""):
        count_event(state,"pending_clears")
    # Only in-flight physical key codes; never logged. Clear at boundaries
    # and before Clink saves keyboard state on close.
    state["pending"] = ""
    state["pending_layout"] = ""
    state["pending_source"] = ""
    state["pending_valid"] = valid

def settings(state):
    count=state.get("counts",{})
    ident=current_layout()
    return vstack([
        text("中文候选增强 · 原生九键适配 V0.10",weight="semibold"),
        text("仅补充候选，不修改原生输入或自动纠错。",size=13),
        toggle("启用候选增强",state.get("enabled",False),action="enabled"),
        toggle("原生九键适配（同码反查/分组事件）",state.get("t9",False),action="t9"),
        text("布局识别："+("已识别" if native_layout_active(state) else "未识别")+"；当前布局标识："+ident,size=12),
        button("绑定当前原生简体拼音12-Key","bind_native"),
        text("仅当前确实选择原生简体拼音12-Key时按绑定。请不要绑定全拼或其他键盘。",size=12),
        button("取消布局绑定","unbind_native",style="destructive"),
        toggle("上下文联想（读取光标前短文本）",state.get("context_hint",False),action="context_hint"),
        toggle("学习内置短语选择次数（本地）",state.get("learn",False),action="learn"),
        toggle("仅计数诊断（无输入内容）",state.get("diagnostics",False),action="diagnostics"),
        text("入口: key "+str(count.get("key_in",0))+" / suggestions "+str(count.get("sg_in",0)),size=13),
        text("门控: field "+str(count.get("field_denied",0))+" / language "+str(count.get("lang_denied",0))+" / variant "+str(count.get("lang_variant",0))+" / error "+str(count.get("lang_error",0)),size=13),
        text("开关拦截: disabled "+str(count.get("disabled",0))+" / T9 off "+str(count.get("t9_off",0)),size=13),
        text("字段: default "+str(count.get("field_default",0))+" / search "+str(count.get("field_search",0))+" / other "+str(count.get("field_other",0)),size=13),
        text("other: special "+str(count.get("known_special",0))+" / unknown "+str(count.get("unknown_field",0)),size=12),
        text("调用 "+str(count.get("calls",0))+" / 全拼 "+str(count.get("latin",0))+
             " / 数字 "+str(count.get("digits",0))+" / 空 "+str(count.get("empty",0))+
             " / 其他 "+str(count.get("other",0))+" / 命中 "+str(count.get("hits",0)),size=13),
        text("同码反查 "+str(count.get("remap",0))+" / 命中 "+str(count.get("remap_hits",0))+
             " / 分组实码命中 "+str(count.get("capture_hits",0)),size=13),
        text("按键事件：整组 "+str(count.get("group_keys",0))+" / 数字 "+str(count.get("digit_keys",0))+
             " / 单字母 "+str(count.get("single_keys",0))+" / 其他 "+str(count.get("other_keys",0)),size=13),
        text("布局未识别 "+str(count.get("layout_blocked",0))+" / 非字母平面 "+str(count.get("plane_blocked",0)),size=13),
        text("实码入队 "+str(count.get("queued",0))+" / 当前长度 "+str(len(state.get("pending","")))+
             " / 最长 "+str(count.get("max_pending",0))+" / 实码检索 "+str(count.get("capture_tries",0))+
             " / 未就绪 "+str(count.get("key_disarmed",0))+" / 键位拦截 "+str(count.get("key_guard",0)),size=13),
        text("挂起期间：空回调 "+str(count.get("empty_with_pending",0))+" / 字母回调 "+str(count.get("latin_with_pending",0))+
             " / 短读音 "+str(count.get("short_readings",0)),size=13),
        text("边界：字段 "+str(count.get("field_events",0))+" / 完词 "+str(count.get("word_events",0))+
             " / 选词 "+str(count.get("suggestion_events",0))+" / 退格 "+str(count.get("backspace_events",0))+
             " / 关闭 "+str(count.get("close_events",0))+" / 语言 "+str(count.get("language_events",0))+
             " / 清空 "+str(count.get("pending_clears",0))+" / 源切换 "+str(count.get("source_changes",0)),size=13),
        button("清除学习记录","reset_learn",style="destructive"),
        button("清除诊断计数","reset_counts",style="destructive")
    ])

def on_action(action,value,state):
    if action in ["enabled","t9","context_hint","learn","diagnostics"]:
        state[action] = value == True
        if action in ["enabled","t9"]:
            reset_pending(state,state.get("enabled",False) and state.get("t9",False) and state.get("field_kind","")=="default")
        if action == "learn" and not value:
            state["learned"] = {}
        if action == "diagnostics" and not value:
            state["counts"] = fresh_counts()
    elif action == "bind_native":
        ident=current_layout()
        if not layout_excluded(ident):
            state["bound_native"]=ident
        reset_pending(state,False)
    elif action == "unbind_native":
        state["bound_native"]=""
        reset_pending(state,False)
    elif action == "reset_learn":
        state["learned"]={}
    elif action == "reset_counts":
        state["counts"]=fresh_counts()
    return state

def on_field(kind,state):
    # Do not carry learned numeric IDs across an index revision.
    ensure_lexicon_revision(state)
    count_event(state,"field_events")
    category=kind if kind in ["default","search"] else "other"
    count_event(state,"field_"+category)
    if category=="other":
        count_event(state,"known_special" if kind in ["email","url","number","phone","password"] else "unknown_field")
    state["field_kind"] = category
    reset_pending(state,category=="default")
    return state

def on_close(state):
    count_event(state,"close_events")
    state["field_kind"] = ""
    reset_pending(state,False)
    return state

def on_language(code,state):
    count_event(state,"language_events")
    reset_pending(state,False)
    return state

def on_word(word,state):
    count_event(state,"word_events")
    reset_pending(state,True)
    return state

def on_backspace(state):
    count_event(state,"backspace_events")
    if state.get("pending_valid",False):
        state["pending"]=state.get("pending","")[:-1]
    return state

def allowed(state,probe=False):
    if state.get("field_kind","") != "default":
        if probe:
            count_event(state,"field_denied")
        return False
    try:
        code=str(setting("language")).lower().replace("_","-")
    except:
        if probe:
            count_event(state,"lang_error")
        return False
    if code in ["zh","zh-cn","zh-sg","zh-hans","zh-hans-cn","zh-hans-sg"]:
        return True
    if probe:
        count_event(state,"lang_denied")
        if code.startswith("zh-") or code.startswith("chinese") or code=="zhhans":
            count_event(state,"lang_variant")
    return False

def count_event(state,label):
    if state.get("diagnostics",False):
        counts=state.get("counts",{})
        counts[label]=min(counts.get(label,0)+1,999999)
        state["counts"]=counts

def normalize(word):
    raw=str(word).lower()
    if len(raw)>48:
        return ""
    out=""
    for ch in raw:
        if ch=="ü":
            out=out+"v"
        elif ch in DIGIT_MAP:
            out=out+ch
        elif ch not in ["'"," "]:
            return ""
    return out

def to_digits(reading):
    out=""
    for ch in reading:
        digit=DIGIT_MAP.get(ch,"")
        if not digit:
            return ""
        out=out+digit
    return out

def letter_plane():
    try:
        snapshot=context()
        if snapshot.get("selected",""):
            return False
        plane=str(snapshot.get("plane","")).lower()
    except:
        return False
    return plane in ["abc","letters","letter","alphabetic","alphabet","text"]

def digit_string(word):
    if not word:
        return False
    for ch in word:
        if ch not in "0123456789":
            return False
    return True

def valid_digits(word):
    if len(word)<4 or len(word)>30:
        return False
    for ch in word:
        if ch not in "23456789":
            return False
    return True

def on_key(key,state):
    count_event(state,"key_in")
    if not allowed(state,True):
        reset_pending(state,False)
        return state
    if not state.get("enabled",False):
        count_event(state,"disabled")
        reset_pending(state,False)
        return state
    if not state.get("t9",False):
        count_event(state,"t9_off")
        reset_pending(state,False)
        return state
    raw=str(key).lower()
    digit=GROUP_MAP.get(raw,"")
    if digit:
        kind="group"
        count_event(state,"group_keys")
    elif len(raw)==1 and raw in "23456789":
        kind="digit"
        digit=raw
        count_event(state,"digit_keys")
    elif len(raw)==1 and raw in DIGIT_MAP:
        count_event(state,"single_keys")
        reset_pending(state,False)
        return state
    else:
        count_event(state,"other_keys")
        reset_pending(state,raw in [" ","\n","return","space"])
        return state
    if not native_layout_active(state) or not letter_plane():
        count_event(state,"key_guard")
        reset_pending(state,False)
        return state
    if not state.get("pending_valid",False):
        count_event(state,"key_disarmed")
        return state
    ident=current_layout()
    old=state.get("pending","")
    if len(old)>=30 or (old and (state.get("pending_layout","")!=ident or state.get("pending_source","")!=kind)):
        count_event(state,"source_changes")
        reset_pending(state,False)
        return state
    state["pending"]=old+digit
    state["pending_layout"]=ident
    state["pending_source"]=kind
    count_event(state,"queued")
    if state.get("diagnostics",False):
        counts=state.get("counts",{})
        counts["max_pending"]=max(counts.get("max_pending",0),len(state["pending"]))
        state["counts"]=counts
    return state

def pinyin_fingerprint(reading):
    # Each letter is encoded by its position in its known T9 group.
    # Pack three 2-bit positions per ASCII symbol. Code length disambiguates pad.
    acc=0
    n=0
    out=""
    for ch in reading:
        pos=LETTER_OFFSET.get(ch,-1)
        if pos<0:
            return ""
        acc=acc*4+pos
        n+=1
        if n==3:
            out=out+ID_ALPHABET[acc]
            acc=0
            n=0
    if n==1:
        out=out+ID_ALPHABET[acc*16]
    elif n==2:
        out=out+ID_ALPHABET[acc*4]
    return out

def lookup_ids(code,reading=""):
    if not code:
        return []
    key=""
    for pos in range(0,len(code),2):
        if pos+1<len(code):
            key=key+ID_ALPHABET[DIGIT_VALUE[code[pos]]*8+DIGIT_VALUE[code[pos+1]]]
        else:
            key=key+"~"+code[pos]
    bucket=CODEBOOK.get(key[:1],"")
    marker="!"+key[1:]+":"
    if marker not in bucket:
        return []
    packed=bucket.split(marker)[1].split("!")[0]
    if not packed:
        return []
    width=(len(code)+2)//3
    fp=pinyin_fingerprint(reading) if reading else ""
    if reading and not fp:
        return []
    out=[]
    stride=width+2
    for pos in range(0,len(packed),stride):
        if reading and packed[pos:pos+width]!=fp:
            continue
        j=pos+width
        idx=ID_VALUE[packed[j]]*64+ID_VALUE[packed[j+1]]
        if idx not in out:
            out.append(idx)
    return out

def ensure_lexicon_revision(state):
    if state.get("lexicon_revision","")!=LEXICON_REVISION:
        # IDs are frequency ranks in this revision, never carry old selections
        # across changed dictionary order.
        state["learned"]={}
        state["lexicon_revision"]=LEXICON_REVISION

def ranked(indices,state,cap):
    ensure_lexicon_revision(state)
    if not indices:
        return []
    learned=state.get("learned",{}) if state.get("learn",False) else {}
    # Only when explicitly enabled, and only for collisions already matching
    # the complete code: rank a known continuation before other candidates.
    preferred=context_next(state) if state.get("context_hint",False) and len(indices)>1 else []
    position={i:n for n,i in enumerate(indices)}
    seq=sorted(indices,key=lambda i:((-1 if WORDS[i] in preferred else 0),-learned.get(str(i),0),position[i]))
    return [WORDS[i] for i in seq[:cap]]

def context_next(state):
    if not state.get("context_hint",False):
        return []
    try:
        snapshot=context()
        if snapshot.get("selected",""):
            return []
        before=snapshot.get("before","")[-10:]
    except:
        return []
    for start in range(max(0,len(before)-8),len(before)):
        suffix=before[start:]
        if suffix in NEXT_WORDS:
            return [NEXT_WORDS[suffix]]
    return []

def suggestions(word,state):
    count_event(state,"sg_in")
    if not allowed(state,True):
        return []
    raw=str(word)
    reading=normalize(raw)
    if raw=="":
        count_event(state,"empty")
    elif digit_string(raw):
        count_event(state,"digits")
    elif reading:
        count_event(state,"latin")
    else:
        count_event(state,"other")
    count_event(state,"calls")
    if not state.get("enabled",False):
        count_event(state,"disabled")
        return []
    if raw=="":
        if state.get("pending",""):
            count_event(state,"empty_with_pending")
        # Never offer a pending code on an empty/native post-commit callback.
        result=context_next(state)
    else:
        result=ranked(lookup_ids(to_digits(reading),reading),state,1) if reading else []
        if state.get("t9",False):
            if not native_layout_active(state):
                count_event(state,"layout_blocked")
                reset_pending(state,False)
            elif not letter_plane():
                count_event(state,"plane_blocked")
                reset_pending(state,False)
                return []
            else:
                code=raw if valid_digits(raw) else to_digits(reading)
                pending=state.get("pending","")
                if reading and pending:
                    count_event(state,"latin_with_pending")
                if reading and not valid_digits(code):
                    count_event(state,"short_readings")
                # Actual native group events are independent of the guessed
                # reading callback. A complete captured code is authoritative;
                # never substitute a guessed prefix when that code has no match.
                complete=(reading or valid_digits(raw)) and state.get("pending_valid",False) and state.get("pending_layout","")==current_layout() and valid_digits(pending)
                if complete:
                    count_event(state,"capture_tries")
                    result=ranked(lookup_ids(pending),state,2)
                    if result:
                        count_event(state,"capture_hits")
                elif valid_digits(code):
                    count_event(state,"remap")
                    mapped=ranked(lookup_ids(code),state,2)
                    if mapped:
                        count_event(state,"remap_hits")
                        if reading and result:
                            for item in mapped:
                                if item not in result and len(result)<2:
                                    result.append(item)
                        else:
                            result=mapped[:1]
    if result:
        count_event(state,"hits")
    return result

def on_suggestion(word,state):
    count_event(state,"suggestion_events")
    reset_pending(state,True)
    if not state.get("enabled",False) or not allowed(state):
        return state
    count_event(state,"choices")
    if not state.get("learn",False):
        return state
    ensure_lexicon_revision(state)
    idx=-1
    for i in range(len(WORDS)):
        if WORDS[i]==word:
            idx=i
            break
    if idx<0:
        return state
    old=state.get("learned",{})
    key=str(idx)
    if key in old or len(old)<200:
        old[key]=min(old.get(key,0)+1,30)
    state["learned"]=old
    return state
