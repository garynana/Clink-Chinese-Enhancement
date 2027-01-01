# Standalone experimental keypad and candidate table; not Clink's native IME.
# No user text is persisted. Only explicit per-layout activation is retained.
LAYOUT_KEY = "zh9-lab-33-v1"
LAYOUT_NAME = "三列九键 · Z9LAB"
GROUPS = ["ABC","DEF","GHI","JKL","MNO","PQRS","TUV","WXYZ"]
FIRST = {"abc":"a","def":"d","ghi":"g","jkl":"j","mno":"m","pqrs":"p","tuv":"t","wxyz":"w"}
MARKS = {"a":"2","d":"3","g":"4","j":"5","m":"6","p":"7","t":"8","w":"9"}
CAP = 5

def initial():
    return {"enabled":False,"combine":True,"context_hint":False,"diagnostics":False,
            "field_kind":"","bound_layout":"","calibrate":False,"cal_step":0,"cal_id":"",
            "counts":{"group":0,"rewrite":0,"hook":0,"hit":0,"blocked":0}}

def layouts(state):
    return [layout(LAYOUT_KEY,LAYOUT_NAME,icon="keyboard",rows=[
        [layout_key("'",action="insert"),layout_key("ABC",action="insert"),layout_key("DEF",action="insert")],
        [layout_key("GHI",action="insert"),layout_key("JKL",action="insert"),layout_key("MNO",action="insert")],
        [layout_key("PQRS",action="insert"),layout_key("TUV",action="insert"),layout_key("WXYZ",action="insert")],
        [layout_key("⌫",action="delete"),layout_key("→",action="right"),layout_key("⇧",action="shift")]
    ])]

def layout_id():
    try:
        return str(setting("layout"))
    except:
        return ""

def own_id(ident):
    low = ident.lower()
    return LAYOUT_KEY in low or "z9lab" in low

def custom_id(ident):
    low = ident.lower()
    return low.startswith("custom-") or low.startswith("custom_") or own_id(ident)

def active(state):
    if not state.get("enabled",False) or state.get("field_kind","") != "default":
        return False
    ident = layout_id()
    if not ident:
        return False
    return own_id(ident) or (custom_id(ident) and ident == state.get("bound_layout",""))

def settings(state):
    cal = state.get("cal_step",0)
    counts = state.get("counts",{})
    return vstack([
        text("三列九键 · 独立候选",weight="semibold"),
        text("先在 布局 → 排列选择「三列九键 · Z9LAB」，非原生拼音引擎。",size=13),
        toggle("启用独立九键候选",state.get("enabled",False),action="enabled"),
        toggle("完整短句组合",state.get("combine",True),action="combine"),
        toggle("上下文联想（可选）",state.get("context_hint",False),action="context_hint"),
        text("绑定：已校准 " + ("是" if state.get("bound_layout","") else "否") +
             "；校准步骤 " + str(cal) + "/8",size=13),
        button("开始自定义布局校准", "calibrate"),
        text("若开启后不生效：先选本插件布局，在空白便笺依次点 ABC、DEF、GHI、JKL、MNO、PQRS、TUV、WXYZ。校准期间不改文字；成功后删除测试串。",size=12),
        button("解除布局绑定", "unbind",style="destructive"),
        toggle("仅计数诊断",state.get("diagnostics",False),action="diagnostics"),
        text("分组 "+str(counts.get("group",0))+" · 折叠 "+str(counts.get("rewrite",0))+
             " · 候选 "+str(counts.get("hook",0))+" · 命中 "+str(counts.get("hit",0))+
             " · 阻断 "+str(counts.get("blocked",0)),size=13),
        button("清除诊断计数","reset_counts",style="destructive")
    ])

def on_action(action,value,state):
    if action in ["enabled","combine","context_hint","diagnostics"]:
        state[action] = value == True
        if action == "enabled" and not value:
            state["calibrate"] = False
            state["cal_step"] = 0
            state["cal_id"] = ""
        if action == "diagnostics" and not value:
            state["counts"] = initial()["counts"]
    elif action == "calibrate":
        state["calibrate"] = True
        state["cal_step"] = 0
        state["cal_id"] = ""
        state["bound_layout"] = ""
    elif action == "unbind":
        state["bound_layout"] = ""
        state["calibrate"] = False
        state["cal_step"] = 0
        state["cal_id"] = ""
    elif action == "reset_counts":
        state["counts"] = initial()["counts"]
    return state

def count(state,key):
    if state.get("diagnostics",False):
        d = state.get("counts",{})
        d[key] = min(d.get(key,0)+1,999999)
        state["counts"] = d

def on_field(kind,state):
    state["field_kind"] = kind
    if kind != "default":
        state["cal_step"] = 0
        state["cal_id"] = ""
    return state

def on_close(state):
    state["field_kind"] = ""
    state["cal_step"] = 0
    state["cal_id"] = ""
    return state

def read_snapshot():
    try:
        return context()
    except:
        return {}

def has_suffix(snapshot,key):
    if snapshot.get("selected",""):
        return False
    before = snapshot.get("before","")
    return len(before)>=len(key) and before[-len(key):].lower() == key.lower()

def calibrate_key(key,state):
    # A user-triggered calibration verifies eight full grouped keys as committed
    # text in the same custom layout. No document mutation during calibration.
    if not state.get("enabled",False) or state.get("field_kind","") != "default":
        return
    ident = layout_id()
    if not custom_id(ident):
        return
    index = state.get("cal_step",0)
    if index >= len(GROUPS):
        index = 0
    snap = read_snapshot()
    expected = GROUPS[index]
    same = index == 0 or state.get("cal_id","") == ident
    # Require the entire sequential test suffix, not just a single matching key.
    probe = ""
    for i in range(index+1):
        probe = probe + GROUPS[i]
    if same and key.upper() == expected and has_suffix(snap,probe):
        state["cal_id"] = ident
        state["cal_step"] = index+1
        if state["cal_step"] == len(GROUPS):
            state["bound_layout"] = ident
            state["calibrate"] = False
            state["cal_id"] = ""
        return
    if key.upper() == GROUPS[0] and has_suffix(snap,GROUPS[0]):
        state["cal_id"] = ident
        state["cal_step"] = 1
    else:
        state["cal_id"] = ""
        state["cal_step"] = 0

def on_key(key,state):
    low = str(key).lower()
    if state.get("calibrate",False):
        calibrate_key(str(key),state)
        return state
    if low not in FIRST:
        return state
    if not active(state):
        return state
    count(state,"group")
    snap = read_snapshot()
    if not has_suffix(snap,str(key)):
        count(state,"blocked")
        return state
    # Host has already inserted precisely this grouped key. Fold only that
    # suffix, never a prefix, selection or other layout.
    mark = FIRST[low]
    replace(len(key),mark)
    count(state,"rewrite")
    return state

def marker_segments(word):
    if not word or len(word)>36:
        return []
    parts = []
    part = ""
    for ch in word.lower():
        if ch == "'":
            if not part:
                return []
            parts.append(part)
            part = ""
        elif ch in MARKS:
            part = part + MARKS[ch]
        else:
            return []
    if not part:
        return []
    parts.append(part)
    if len(parts)>5:
        return []
    return parts

def exact_token(snapshot,word):
    if not word or not has_suffix(snapshot,word):
        return False
    before = snapshot.get("before","")
    # Reject a partial word supplied after an apostrophe or within a marker run.
    # Allow a preceding committed Hanzi, space or punctuation.
    if len(before)>len(word):
        previous = before[-len(word)-1].lower()
        if previous in MARKS or previous == "'" or previous in "abcdefghijklmnopqrstuvwxyz":
            return False
    return True

def uniq(items,cap):
    out = []
    for item in items:
        if item not in out:
            out.append(item)
            if len(out)>=cap:
                return out
    return out

def combine_full(seq):
    # Full-consumption bounded dynamic search. The only returned states are
    # indexed at len(seq). No greedy prefix result can reach the suggestion bar.
    if len(seq)>30:
        return []
    paths = {0:[["",0,0]]}
    for start in range(len(seq)):
        current = paths.get(start,[])
        if not current:
            continue
        for end in range(start+1,min(len(seq),start+24)+1):
            words = DICT.get(seq[start:end],[])
            if not words:
                continue
            candidates = paths.get(end,[])
            for path in current:
                if path[2]>=4:
                    continue
                for rank in range(min(2,len(words))):
                    word = words[rank]
                    if len(word)==1:
                        penalty = 22
                    else:
                        penalty = 7
                    score = path[1]+penalty+rank*2
                    candidates.append([path[0]+word,score,path[2]+1])
            candidates = sorted(candidates,key=lambda c: (c[1],c[2]))
            paths[end] = candidates[:4]
    return uniq([v[0] for v in paths.get(len(seq),[])],CAP)

def lookup(parts,state):
    if not parts:
        return []
    result = [""]
    for seq in parts:
        words = DICT.get(seq,[])[:CAP]
        if not words and state.get("combine",True):
            words = combine_full(seq)
        if not words:
            return []
        joined = []
        for prefix in result:
            for word in words:
                joined.append(prefix+word)
        result = uniq(joined,CAP)
    return result

def next_hint(snapshot,state):
    if not state.get("context_hint",False) or snapshot.get("selected",""):
        return []
    before = snapshot.get("before","")[-8:]
    if not before or before[-1].lower() in MARKS or before[-1] == "'":
        return []
    for start in range(len(before)):
        if before[start:] in NEXT:
            return [NEXT[before[start:]]]
    return []

def suggestions(word,state):
    if not active(state) or state.get("calibrate",False):
        return []
    count(state,"hook")
    snapshot = read_snapshot()
    if word == "":
        out = next_hint(snapshot,state)
    else:
        if not exact_token(snapshot,str(word)):
            count(state,"blocked")
            return []
        out = lookup(marker_segments(str(word)),state)
    if out:
        count(state,"hit")
    return out

def correct(word,fix,state):
    # In the dedicated layout, don't automatically replace the marker string
    # on Space. User must select a candidate; other layouts get no opinion.
    if active(state) and marker_segments(str(word)):
        return False
    return None
