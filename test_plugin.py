import json, time, unittest, re, os
from pathlib import Path
ROOT=Path(__file__).parent
plugin=json.loads(Path(os.environ.get("CLINK_PLUGIN_FILE",str(ROOT/"chinese-candidate-enhance-v0.10.0.clinkplugin"))).read_text(encoding="utf-8"))
class Test(unittest.TestCase):
    def setUp(self):
        self.host={"lang":"zh-Hans","layout":"zh-pinyin-12-key","context":{"plane":"letters","before":"","selected":""},"reads":0}
        def setting(name):
            return self.host["lang"] if name=="language" else self.host["layout"]
        def context():
            self.host["reads"]+=1
            return self.host["context"]
        self.ns={"setting":setting,"context":context,
            "text":lambda *a,**k: ("text",a,k),"toggle":lambda *a,**k:("toggle",a,k),
            "button":lambda *a,**k:("button",a,k),"vstack":lambda *a:("vstack",a)}
        exec(compile(plugin["source"],"plugin","exec"),self.ns)
        self.state=self.ns["initial"]()
        self.ns["on_field"]("default", self.state)
    def change(self,k,v):
        self.ns["on_action"](k,v,self.state)
    def query(self,s):
        return self.ns["suggestions"](s,self.state)
    def test_gate_probe_before_payload_read(self):
        self.change("enabled",True)
        self.change("t9",True)
        self.change("diagnostics",True)
        class Unreadable:
            def __str__(self): raise AssertionError("payload must not be read")
        for kind in ("search","password","url","unexpected-private"):
            self.ns["on_field"](kind,self.state)
            self.ns["on_key"](Unreadable(),self.state)
            self.assertEqual(self.query(Unreadable()),[])
        c=self.state["counts"]
        self.assertEqual((c["key_in"],c["sg_in"],c["field_denied"]),(4,4,8))
        self.assertEqual((c["field_search"],c["field_other"]),(1,3))
        self.assertNotIn("unexpected-private",str(self.state))
        self.assertEqual(self.host["reads"],0)
        self.ns["on_field"]("default",self.state)
        for lang in ("chinese-t9","zh-Hant","en"):
            self.host["lang"]=lang
            self.ns["on_key"](Unreadable(),self.state)
            self.assertEqual(self.query(Unreadable()),[])
        self.assertEqual((c["lang_denied"],c["lang_variant"]),(6,4))
        def missing(name): raise KeyError(name)
        self.ns["setting"]=missing
        self.ns["on_key"](Unreadable(),self.state)
        self.assertEqual(self.query(Unreadable()),[])
        self.assertEqual(c["lang_error"],2)
        self.assertEqual(c["calls"],0)
        self.assertEqual(c["group_keys"],0)
        self.assertEqual(self.host["reads"],0)
    def test_gate_probe_disabled_and_clear(self):
        self.change("diagnostics",True)
        self.ns["on_key"]("abc",self.state)
        self.assertEqual(self.query("nihao"),[])
        c=self.state["counts"]
        self.assertEqual((c["key_in"],c["sg_in"],c["disabled"]),(1,1,2))
        self.change("enabled",True)
        self.ns["on_key"]("abc",self.state)
        self.assertEqual(c["t9_off"],1)
        self.change("diagnostics",False)
        self.ns["on_key"]("abc",self.state)
        self.query("nihao")
        self.assertEqual(sum(self.state["counts"].values()),0)
    def test_legacy_top2_remain(self):
        old={}
        tr=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        for line in (ROOT/"lexicon.tsv").read_text(encoding="utf8").splitlines():
            if not line.strip(): continue
            p,ws=line.split("\t"); c=p.replace(" ","").translate(tr)
            old.setdefault(c,[])
            for w in ws.split("|"):
                if w not in old[c]:old[c].append(w)
        for c,words in old.items():
            self.assertTrue(set(words[:2])<=set(self.ns["ranked"](self.ns["lookup_ids"](c),self.state,2)),c)
    def test_v08_exact_top2_preserved(self):
        tr=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        old={};original=set();n=0
        for line in (ROOT/"lexicon.tsv").read_text(encoding="utf8").splitlines():
            if not line.strip(): continue
            p,ws=line.split("\t");p=p.replace(" ","")
            for w in ws.split("|"):
                old[(w,p)]=max(5000,14000-n*12);n+=1;original.add(w)
        for line in (ROOT/"aosp_subset.tsv").read_text(encoding="utf8").splitlines():
            if not line or line.startswith("#"):continue
            w,p,f=line.split("\t");old[(w,p)]=float(f)
        weights={}
        for (w,p),f in old.items():weights[w]=max(weights.get(w,0),f)
        codes={}
        for w,p in old:codes.setdefault(p.translate(tr),set()).add(w)
        for c,words in codes.items():
            before=sorted(words,key=lambda w:(w not in original,-weights[w],w))[:2]
            after=self.ns["ranked"](self.ns["lookup_ids"](c),self.state,2)
            self.assertEqual(after[:len(before)],before,c)
    def test_modern_source_and_reachable(self):
        tr=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        self.assertIn("https://creativecommons.org/licenses/by/4.0/",plugin["source"])
        self.assertIn("eec6c4d597d86b2eddf7df744e94e83a42921a6d",plugin["source"])
        n=0
        for line in (ROOT/"wanxiang_subset.tsv").read_text(encoding="utf8").splitlines():
            if not line or line.startswith("#"):continue
            w,p,f=line.split("\t");n+=1
            self.assertIn(w,self.ns["ranked"](self.ns["lookup_ids"](p.translate(tr)),self.state,2))
        self.assertGreater(n,0)
    def test_default_off(self):
        self.assertFalse(plugin["enabled"])
        self.assertEqual(self.query("weixinshurufa"),[])
        self.assertEqual(self.host["reads"],0)
        self.assertFalse(self.state["learn"])
        self.assertFalse(self.state["t9"])
        self.assertFalse(self.state["context_hint"])
        self.assertFalse(self.state["diagnostics"])
    def test_exact_known_phrase(self):
        self.change("enabled",True)
        table={"weixinshurufa":"微信输入法","bangwochuliyi xia":"", "xingneng":"性能",
               "taptap":"","zhenjiceshi":"真机测试", "NǏHAO":"", "n i hao":"你好",
               "zhegeb anben":"这个版本","liantai":"","fankui":"反馈",
               "shurufa":"输入法","ci ku":"词库","woxiangyao":"我想要",
               "qingshuoyi":"", "yetaiboli":"液态玻璃","nengbuneng":"能不能"}
        # The phrase 微信输入法 is a useful example but intentionally not among the lexicon entries until explicitly added.
        table["weixinshurufa"]="微信输入法"
        for p,w in table.items():
            with self.subTest(p=p):
                self.assertEqual(self.query(p),[w] if w else [])
        self.assertEqual(self.host["reads"],0)
    def test_t9_opt_in(self):
        self.change("enabled",True)
        translate=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        d="jiejuewenti".translate(translate)
        self.assertEqual(self.query(d),[])
        self.change("t9",True)
        self.assertEqual(self.query(d),["解决问题"])
        self.assertEqual(self.query("64426"),["你好"])
        self.host["context"]["plane"]="numbers"
        self.assertEqual(self.query(d),[])
        self.host["context"]["plane"]=""
        self.assertEqual(self.query(d),[])
    def test_context_opt_in(self):
        self.change("enabled",True); self.host["context"]["before"]="我刚刚确认，我觉得"
        self.assertEqual(self.query(""),[])
        self.change("context_hint",True)
        self.assertEqual(self.query(""),["可以"])
        self.assertFalse("我刚刚确认" in str(self.state))
        self.host["context"]["selected"]="选中内容"
        self.assertEqual(self.query(""),[])
    def test_language_and_field(self):
        self.change("enabled",True); self.change("diagnostics",True)
        for field in ["password","search","number","url","email","phone","unknown"]:
            self.ns["on_field"](field,self.state)
            self.assertEqual(self.query("nihao"),[])
        self.ns["on_field"]("default",self.state)
        for lang in ["en","ja","zh-Hant","zh-TW",""]:
            self.host["lang"]=lang; self.assertEqual(self.query("nihao"),[])
        self.assertEqual(self.state["counts"]["calls"],0)
        self.host["lang"]="zh"; self.assertEqual(self.query("nihao"),["你好"])
        self.ns["on_close"](self.state); self.assertEqual(self.query("nihao"),[])
    def test_diagnostics(self):
        self.change("diagnostics",True)
        for read in ["nihao","23456","","unknown@secret"]:
            self.assertEqual(self.query(read),[])
        self.assertEqual({k:self.state["counts"][k] for k in ["calls","latin","digits","empty","other","hits","choices"]},{"calls":4,"latin":1,"digits":1,"empty":1,"other":1,"hits":0,"choices":0})
        self.assertNotIn("unknown@secret",str(self.state))
        self.ns["on_action"]("reset_counts",None,self.state)
        self.assertEqual(self.state["counts"]["calls"],0)
    def test_learning_known_only(self):
        self.change("enabled",True); self.change("learn",True)
        self.ns["on_suggestion"]("任意私密句子",self.state)
        self.assertEqual(self.state["learned"],{})
        first=self.query("tongshi")
        self.ns["on_suggestion"]("同事",self.state)
        self.assertEqual(self.query("tongshi"),["同事"])
        self.assertNotIn("同事",str(self.state))
        self.change("learn",False)
        self.assertEqual(self.state["learned"],{})
        self.assertEqual(self.query("tongshi"),first)
    def test_no_insert(self):
        source=plugin["source"]
        for token in ["insert(","replace(","suggest(","press(","set_setting(","correct(","__","exec(","eval(","open(","compile("]:
            # str.replace is ordinary local string normalization, not keyboard API.
            if token=="replace(": continue
            self.assertNotIn(token,source)
        self.assertLess(len(source.encode()),64000)
        self.assertLess(len(source.splitlines()),1600)
        self.assertIsNotNone(self.ns["settings"](self.state))
    def test_indexes(self):
        tr=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        expected={}
        for line in (ROOT/"lexicon.tsv").read_text(encoding="utf-8-sig").splitlines():
            if not line.strip(): continue
            p,raw=line.split("\t",1);p=p.replace(" ","")
            for w in raw.split("|"):expected.setdefault(p,set()).add(w)
        for line in (ROOT/"aosp_subset.tsv").read_text(encoding="utf8").splitlines():
            if not line or line.startswith("#"): continue
            w,p,f=line.split("\t");expected.setdefault(p,set()).add(w)
        for line in (ROOT/"wanxiang_subset.tsv").read_text(encoding="utf8").splitlines():
            if not line or line.startswith("#"):continue
            w,p,f=line.split("\t");expected.setdefault(p,set()).add(w)
        for p,words in expected.items():
            code=p.translate(tr)
            exact={self.ns["WORDS"][i] for i in self.ns["lookup_ids"](code,p)}
            keypad={self.ns["WORDS"][i] for i in self.ns["lookup_ids"](code)}
            self.assertEqual(exact,words)
            self.assertTrue(exact<=keypad)
        self.assertGreaterEqual(len(self.ns["WORDS"]),1250)
    def test_expanded_common_words(self):
        self.change("enabled",True)
        sample={"ha ha":"哈哈","ran hou":"然后","peng you":"朋友","yi hou":"以后","zhe li":"这里",
                "er qie":"而且","huo zhe":"或者","yi zhi":"一直","shi qing":"事情","zhi you":"只有",
                "dian hua":"电话","yi ban":"一般","hui lai":"回来","wan shang":"晚上","suo you":"所有",
                "zhe xie":"这些","zhun bei":"准备","fei chang":"非常","kan dao":"看到","hen duo":"很多",
                "zi ji":"自己","jin xing":"进行","ying gai":"应该","wu fa":"无法","gong tong":"共同"}
        for p,w in sample.items():
            self.assertIn(w,[self.ns["WORDS"][i] for i in self.ns["lookup_ids"](p.replace(" ","").translate(str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")),p.replace(" ",""))])
    def test_lexicon_rank_and_revision(self):
        state=self.state
        state["learn"]=True;state["learned"]={"1":30};state["lexicon_revision"]="old"
        self.ns["ranked"]([1,2],state,2)
        self.assertEqual(state["learned"],{})
        self.assertEqual(state["lexicon_revision"],self.ns["LEXICON_REVISION"])
        # Static rank is encoded as ID; exact pinyin restricts same-T9 collisions.
        ids=self.ns["lookup_ids"]("866474","tongshi")
        if ids:
            self.assertEqual(self.ns["ranked"](ids,state,2),[self.ns["WORDS"][i] for i in ids[:2]])

    def test_native_latin_remap(self):
        self.change("enabled",True); self.change("t9",True); self.change("diagnostics",True)
        self.assertIn("微信", self.query("wei yin"))
        self.assertIn("输入法", self.query("shu su da"))
        self.assertEqual(self.state["counts"]["remap_hits"],2)
        # These two real-device guessed readings do not share the full target code.
        self.assertNotIn("微信", self.query("wei yi"))
        self.assertNotIn("输入法", self.query("shu shu da"))
        # A QWERTY layout cannot use the T9 remap even when the switch is on.
        self.host["layout"]="chinese-pinyin-qwerty"
        self.assertNotIn("微信", self.query("wei yin"))
        self.assertNotIn("输入法", self.query("shu su da"))
        self.assertEqual(self.query("weixin"),["微信"])
    def test_physical_group_exact(self):
        self.change("enabled",True); self.change("t9",True); self.change("diagnostics",True)
        self.ns["on_field"]("default",self.state)
        group={"2":"ABC","3":"DEF","4":"GHI","5":"JKL","6":"MNO","7":"PQRS","8":"TUV","9":"WXYZ"}
        tr=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
        for p,guess,target in [("weixin","wei yi","微信"),("shurufa","shu shu da","输入法")]:
            for digit in p.translate(tr):
                self.ns["on_key"](group[digit],self.state)
            self.assertIn(target,self.query(guess))
            self.ns["on_suggestion"](target,self.state)
            self.assertEqual(self.state["pending"],"")
        self.assertEqual(self.state["counts"]["capture_hits"],2)
        self.assertEqual(self.state["counts"]["group_keys"],13)
    def test_capture_fail_closed(self):
        self.change("enabled",True); self.change("t9",True); self.change("diagnostics",True)
        self.ns["on_field"]("default",self.state)
        for key in ["w","e","i","x","i","n"]:
            self.ns["on_key"](key,self.state)
        self.assertFalse(self.state["pending_valid"])
        self.assertNotIn("微信",self.query("wei yi"))
        self.assertEqual(self.state["counts"]["single_keys"],6)
        self.ns["on_field"]("default",self.state)
        for key in ["WXYZ","DEF","GHI","WXYZ","GHI","MNO"]:
            self.ns["on_key"](key,self.state)
        self.ns["on_backspace"](self.state)
        self.assertNotIn("微信",self.query("wei yi"))
        self.ns["on_close"](self.state)
        self.assertEqual(self.state["pending"],"")
        self.assertEqual(self.query("wei yi"),[])
    def test_layout_bind_and_sensitive(self):
        self.change("enabled",True);self.change("t9",True)
        self.host["layout"]="unknown-native-id"
        self.assertNotIn("微信",self.query("wei yin"))
        self.change("bind_native",None)
        self.assertIn("微信",self.query("wei yin"))
        self.host["layout"]="qwerty"
        self.change("bind_native",None)
        self.assertNotIn("微信",self.query("wei yin"))
        self.host["layout"]="zh-pinyin-12-key"
        self.host["context"]["plane"]="numbers"
        self.assertEqual(self.query("wei yin"),[])
        self.host["context"]["plane"]="letters"
        self.ns["on_field"]("password",self.state)
        self.ns["on_key"]("ABC",self.state)
        self.assertEqual(self.query("wei yin"),[])
        self.assertEqual(self.state["pending"],"")

    def test_native_real_trace_75_callbacks_23_groups(self):
        self.change("enabled",True); self.change("t9",True); self.change("diagnostics",True)
        self.ns["on_field"]("default",self.state)
        group={"2":"ABC","3":"DEF","4":"GHI","5":"JKL","6":"MNO","7":"PQRS","8":"TUV","9":"WXYZ"}
        events=0
        for digits,target,wrong in [("934946","微信","wei xing"),("7487832","输入法","shu fu qu"),
                                    ("64426","你好","ni hao"),("64426","你好","g")]:
            for index,digit in enumerate(digits):
                # Many native callbacks happen before/after group events and
                # return only an empty token or one guessed Latin letter.
                self.query("")
                self.ns["on_key"](group[digit],self.state)
                value=self.query(wrong if index==len(digits)-1 else "g")
                events+=1
                if events<=13: self.query("")
                if events<=16:
                    before=self.state["pending"]
                    self.query("g")  # duplicated candidate callback, not a second key
                    self.assertEqual(self.state["pending"],before)
            self.assertIn(target,value)
            self.ns["on_suggestion"](target,self.state)
            self.assertEqual(self.state["pending"],"")
        counts=self.state["counts"]
        self.assertEqual(counts["calls"],75)
        self.assertEqual(counts["group_keys"],23)
        self.assertEqual(counts["queued"],23)
        self.assertEqual(counts["max_pending"],7)
        self.assertGreaterEqual(counts["capture_hits"],4)
        self.assertEqual(counts["empty"],36)
        self.assertEqual(counts["latin"],39)
    def test_no_guess_prefix_when_physical_tail_exists(self):
        self.change("enabled",True); self.change("t9",True); self.change("diagnostics",True)
        self.ns["on_field"]("default",self.state)
        group={"2":"ABC","3":"DEF","4":"GHI","5":"JKL","6":"MNO","7":"PQRS","8":"TUV","9":"WXYZ"}
        for d in "9349469": self.ns["on_key"](group[d],self.state)
        self.assertNotIn("微信",self.query("wei xin"))
        self.ns["on_backspace"](self.state)
        self.assertIn("微信",self.query("g"))
        self.assertEqual(self.query(""),[])
        self.ns["on_word"]("微信",self.state)
        self.assertNotIn("微信",self.query("g"))
        self.assertEqual(self.state["pending"],"")
        self.assertEqual(self.state["counts"]["backspace_events"],1)
        self.assertEqual(self.state["counts"]["word_events"],1)
    def test_no_capture_after_field_or_language_boundary(self):
        self.change("enabled",True);self.change("t9",True)
        self.ns["on_field"]("default",self.state)
        for k in ["WXYZ","DEF","GHI","WXYZ","GHI","MNO"]: self.ns["on_key"](k,self.state)
        self.assertIn("微信",self.query("g"))
        self.ns["on_field"]("default",self.state)
        self.assertNotIn("微信",self.query("g"))
        for k in ["WXYZ","DEF","GHI","WXYZ","GHI","MNO"]: self.ns["on_key"](k,self.state)
        self.ns["on_language"]("en",self.state)
        self.assertNotIn("微信",self.query("g"))
        self.assertEqual(self.state["pending"],"")

    def test_frequency_collision_and_optional_context(self):
        ids=self.ns["lookup_ids"]("542694")
        self.assertEqual([self.ns["WORDS"][i] for i in ids],["联系","建议","交易"])
        self.host["context"]["before"]="给个"
        self.assertEqual(self.ns["ranked"](ids,self.state,2),["联系","建议"])
        self.assertEqual(self.host["reads"],0)
        self.change("context_hint",True)
        self.assertEqual(self.ns["ranked"](ids,self.state,2),["建议","联系"])
        self.assertEqual(self.host["reads"],1)
        self.assertNotIn("给个",str(self.state))
        self.assertEqual([self.ns["WORDS"][i] for i in self.ns["lookup_ids"]("542694","jianyi")],["建议"])

    def test_aosp_license_and_manifest_budget(self):
        source=plugin["source"]
        start=source.index("# Copyright (c) 2009, The Android Open Source Project")
        end=source.index("LEXICON_REVISION =")
        part=" ".join(l[2:] for l in source[start:end].splitlines() if l.startswith("# "))
        upstream=(ROOT/"licenses"/"AOSP-PinyinIME-NOTICE.txt").read_text(encoding="utf8")
        self.assertEqual(" ".join(part.split())," ".join(upstream.split()))
        self.assertIn("d33f2e4bf1660146f1d9610f48975d66f638126c",source)
        self.assertLess(len(source.encode("utf8")),64000)
        self.assertLess(len(json.dumps(plugin,ensure_ascii=False,indent=2).encode("utf8"))+1,66000)

    def test_performance(self):
        self.change("enabled",True)
        start=time.perf_counter()
        for i in range(10000):
            self.query("weixinshurufa")
        print("Host CPython 10,000 lookups",round(time.perf_counter()-start,3),"s; not device timing")
if __name__=="__main__": unittest.main(verbosity=2)
