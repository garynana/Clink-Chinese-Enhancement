# Clink Chinese candidate booster; no external calls, no text rewriting.
# The dictionary generated below is author-curated, not from WeType.
import re

def initial():
    return {"enabled": False, "t9": False, "context_hint": False, "learn": False,
            "diagnostics": False, "field_kind": "", "learned": {},
            "counts": {"calls": 0, "latin": 0, "digits": 0, "empty": 0, "other": 0, "hits": 0, "choices": 0}}

def settings(state):
    count = state.get("counts", {})
    return vstack([
        text("中文候选增强 · 实验版", weight="semibold"),
        text("仅补充候选，不修改原生词库或自动纠错。", size=13),
        toggle("启用候选增强", state.get("enabled", False), action="enabled"),
        toggle("九键数字模式（需真机验证）", state.get("t9", False), action="t9"),
        toggle("上下文联想（读取光标前短文本）", state.get("context_hint", False), action="context_hint"),
        toggle("学习内置短语选择次数（本地）", state.get("learn", False), action="learn"),
        toggle("仅计数诊断（无输入内容）", state.get("diagnostics", False), action="diagnostics"),
        text("诊断：调用 " + str(count.get("calls", 0)) + " / 全拼 " + str(count.get("latin", 0)) +
             " / 数字 " + str(count.get("digits", 0)) + " / 空 " + str(count.get("empty", 0)) +
             " / 其他 " + str(count.get("other", 0)) + " / 命中 " + str(count.get("hits", 0)),
             size=13),
        button("清除学习记录", "reset_learn", style="destructive"),
        button("清除诊断计数", "reset_counts", style="destructive")
    ])

def on_action(action, value, state):
    if action in ["enabled", "t9", "context_hint", "learn", "diagnostics"]:
        state[action] = value == True
        if action == "learn" and not value:
            state["learned"] = {}
        if action == "diagnostics" and not value:
            state["counts"] = initial()["counts"]
    elif action == "reset_learn":
        state["learned"] = {}
    elif action == "reset_counts":
        state["counts"] = initial()["counts"]
    return state

def on_field(kind, state):
    state["field_kind"] = kind
    return state

def on_close(state):
    state["field_kind"] = ""
    return state

def allowed(state):
    if state.get("field_kind", "") != "default":
        return False
    try:
        code = str(setting("language")).lower().replace("_", "-")
    except:
        return False
    return code in ["zh", "zh-cn", "zh-sg", "zh-hans", "zh-hans-cn", "zh-hans-sg"]

def count_event(state, label):
    if state.get("diagnostics", False):
        counts = state.get("counts", {})
        counts[label] = min(counts.get(label, 0) + 1, 999999)
        state["counts"] = counts

def normalize(word):
    raw = str(word).lower()
    if len(raw) > 48:
        return ""
    if not re.match(r"^[a-zü' ]+$", raw):
        return ""
    return raw.replace("ü", "v").replace("'", "").replace(" ", "")

def safe_digits(word):
    if not re.match(r"^[2-9]{5,30}$", word):
        return False
    try:
        plane = str(context().get("plane", "")).lower()
    except:
        return False
    # Fail closed on unknown or numeric/symbol planes.
    return plane in ["abc", "letters", "letter", "alphabetic", "alphabet", "text"]

def ranked(indices, state, cap):
    if not indices:
        return []
    learned = state.get("learned", {}) if state.get("learn", False) else {}
    seq = sorted(indices, key=lambda i: (-learned.get(str(i), 0), i))
    return [WORDS[i] for i in seq[:cap]]

def context_next(state):
    if not state.get("context_hint", False):
        return []
    try:
        snapshot = context()
        if snapshot.get("selected", ""):
            return []
        before = snapshot.get("before", "")[-10:]
    except:
        return []
    # No content is persisted. Longer matching suffixes win.
    for start in range(max(0, len(before) - 8), len(before)):
        suffix = before[start:]
        if suffix in NEXT_WORDS:
            return [NEXT_WORDS[suffix]]
    return []

def suggestions(word, state):
    # This hook's documented return value only adds candidates at the front.
    # It never alters the native IME or invokes insertion/correction.
    if not allowed(state):
        return []
    raw = str(word)
    count_event(state, "calls")
    if raw == "":
        count_event(state, "empty")
    elif re.match(r"^[0-9]+$", raw):
        count_event(state, "digits")
    elif normalize(raw):
        count_event(state, "latin")
    else:
        count_event(state, "other")
    if not state.get("enabled", False):
        return []
    if raw == "":
        result = context_next(state)
    elif state.get("t9", False) and safe_digits(raw):
        result = ranked(T9.get(raw, []), state, 1)
    else:
        reading = normalize(raw)
        if not reading:
            return []
        result = ranked(PINYIN.get(reading, []), state, 1)
    if result:
        count_event(state, "hits")
    return result

def on_suggestion(word, state):
    if not state.get("enabled", False) or not allowed(state):
        return state
    count_event(state, "choices")
    if not state.get("learn", False):
        return state
    # Learn only numeric IDs of static known words, never custom/typed text.
    idx = WORD_IDS.get(word, -1)
    if idx < 0:
        return state
    old = state.get("learned", {})
    key = str(idx)
    if key in old or len(old) < 200:
        old[key] = min(old.get(key, 0) + 1, 30)
    state["learned"] = old
    return state
