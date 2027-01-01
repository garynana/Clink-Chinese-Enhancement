# Clink Chinese candidate booster. No text rewriting, no network, no raw-input log.
import re

DIGIT_MAP = {"a":"2","b":"2","c":"2","d":"3","e":"3","f":"3","g":"4","h":"4","i":"4","j":"5","k":"5","l":"5","m":"6","n":"6","o":"6","p":"7","q":"7","r":"7","s":"7","t":"8","u":"8","v":"8","w":"9","x":"9","y":"9","z":"9"}
GROUP_MAP = {"abc":"2","def":"3","ghi":"4","jkl":"5","mno":"6","pqrs":"7","tuv":"8","wxyz":"9"}

def fresh_counts():
    return {"calls":0,"latin":0,"digits":0,"empty":0,"other":0,"hits":0,"choices":0,
            "remap":0,"remap_hits":0,"group_keys":0,"digit_keys":0,"single_keys":0,"other_keys":0,
            "capture_hits":0,"layout_blocked":0,"plane_blocked":0}

def initial():
    return {"enabled":False,"t9":False,"context_hint":False,"learn":False,"diagnostics":False,
            "field_kind":"","learned":{},"bound_native":"","pending":"","pending_layout":"",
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
        text("中文候选增强 · 原生九键适配 V0.2",weight="semibold"),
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
        text("调用 "+str(count.get("calls",0))+" / 全拼 "+str(count.get("latin",0))+
             " / 数字 "+str(count.get("digits",0))+" / 空 "+str(count.get("empty",0))+
             " / 其他 "+str(count.get("other",0))+" / 命中 "+str(count.get("hits",0)),size=13),
        text("同码反查 "+str(count.get("remap",0))+" / 命中 "+str(count.get("remap_hits",0))+
             " / 分组实码命中 "+str(count.get("capture_hits",0)),size=13),
        text("按键事件：整组 "+str(count.get("group_keys",0))+" / 数字 "+str(count.get("digit_keys",0))+
             " / 单字母 "+str(count.get("single_keys",0))+" / 其他 "+str(count.get("other_keys",0)),size=13),
        text("布局未识别 "+str(count.get("layout_blocked",0))+" / 非字母平面 "+str(count.get("plane_blocked",0)),size=13),
        button("清除学习记录","reset_learn",style="destructive"),
        button("清除诊断计数","reset_counts",style="destructive")
    ])

def on_action(action,value,state):
    if action in ["enabled","t9","context_hint","learn","diagnostics"]:
        state[action] = value == True
        if action in ["enabled","t9"]:
            reset_pending(state,False)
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
    state["field_kind"] = kind
    reset_pending(state,kind=="default")
    return state

def on_close(state):
    state["field_kind"] = ""
    reset_pending(state,False)
    return state

def on_language(code,state):
    reset_pending(state,False)
    return state

def on_word(word,state):
    reset_pending(state,True)
    return state

def on_backspace(state):
    if state.get("pending_valid",False):
        state["pending"]=state.get("pending","")[:-1]
    return state

def allowed(state):
    if state.get("field_kind","") != "default":
        return False
    try:
        code=str(setting("language")).lower().replace("_","-")
    except:
        return False
    return code in ["zh","zh-cn","zh-sg","zh-hans","zh-hans-cn","zh-hans-sg"]

def count_event(state,label):
    if state.get("diagnostics",False):
        counts=state.get("counts",{})
        counts[label]=min(counts.get(label,0)+1,999999)
        state["counts"]=counts

def normalize(word):
    raw=str(word).lower()
    if len(raw)>48 or not re.match(r"^[a-zü' ]+$",raw):
        return ""
    return raw.replace("ü","v").replace("'","").replace(" ","")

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

def valid_digits(word):
    return re.match(r"^[2-9]{4,30}$",word) != None

def on_key(key,state):
    if not allowed(state) or not state.get("enabled",False) or not state.get("t9",False):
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
    if not native_layout_active(state) or not letter_plane() or not state.get("pending_valid",False):
        reset_pending(state,False)
        return state
    ident=current_layout()
    old=state.get("pending","")
    if len(old)>=30 or (old and (state.get("pending_layout","")!=ident or state.get("pending_source","")!=kind)):
        reset_pending(state,False)
        return state
    state["pending"]=old+digit
    state["pending_layout"]=ident
    state["pending_source"]=kind
    return state

def near_code(a,b):
    # Only compare the two independently obtained codes. No fuzzy lookup:
    # a candidate can be offered solely from a complete indexed sequence.
    if a==b:
        return True
    if not a or not b or abs(len(a)-len(b))>1:
        return False
    if len(a)==len(b):
        diff=0
        for i in range(len(a)):
            if a[i]!=b[i]:
                diff+=1
        return diff==1
    longer=a if len(a)>len(b) else b
    shorter=b if len(a)>len(b) else a
    for i in range(len(longer)):
        if longer[:i]+longer[i+1:]==shorter:
            return True
    return False

def ranked(indices,state,cap):
    if not indices:
        return []
    learned=state.get("learned",{}) if state.get("learn",False) else {}
    seq=sorted(indices,key=lambda i:(-learned.get(str(i),0),i))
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
    if not allowed(state):
        return []
    raw=str(word)
    reading=normalize(raw)
    if raw=="":
        count_event(state,"empty")
    elif re.match(r"^[0-9]+$",raw):
        count_event(state,"digits")
    elif reading:
        count_event(state,"latin")
    else:
        count_event(state,"other")
    count_event(state,"calls")
    if not state.get("enabled",False):
        return []
    if raw=="":
        result=context_next(state)
    else:
        result=ranked(PINYIN.get(reading,[]),state,1) if reading else []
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
                if valid_digits(code):
                    count_event(state,"remap")
                    mapped=ranked(T9.get(code,[]),state,2)
                    if mapped:
                        count_event(state,"remap_hits")
                        if reading and result:
                            for item in mapped:
                                if item not in result and len(result)<2:
                                    result.append(item)
                        else:
                            result=mapped[:1]
                    pending=state.get("pending","")
                    if (state.get("pending_valid",False) and state.get("pending_layout","")==current_layout()
                        and valid_digits(pending) and near_code(pending,code)):
                        physical=ranked(T9.get(pending,[]),state,1)
                        if physical:
                            count_event(state,"capture_hits")
                            result=physical + [item for item in result if item not in physical][:1]
    if result:
        count_event(state,"hits")
    return result

def on_suggestion(word,state):
    reset_pending(state,True)
    if not state.get("enabled",False) or not allowed(state):
        return state
    count_event(state,"choices")
    if not state.get("learn",False):
        return state
    idx=WORD_IDS.get(word,-1)
    if idx<0:
        return state
    old=state.get("learned",{})
    key=str(idx)
    if key in old or len(old)<200:
        old[key]=min(old.get(key,0)+1,30)
    state["learned"]=old
    return state
