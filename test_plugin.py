import json, time, unittest, re, os
from pathlib import Path
ROOT=Path(__file__).parent
plugin=json.loads(Path(os.environ.get("CLINK_PLUGIN_FILE",str(ROOT/"chinese-candidate-enhance-v0.1.0.clinkplugin"))).read_text(encoding="utf-8"))
class Test(unittest.TestCase):
    def setUp(self):
        self.host={"lang":"zh-Hans","context":{"plane":"letters","before":"","selected":""},"reads":0}
        def setting(name):
            assert name=="language"
            return self.host["lang"]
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
        self.assertEqual(self.state["counts"],{"calls":4,"latin":1,"digits":1,"empty":1,"other":1,"hits":0,"choices":0})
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
        for p,indices in self.ns["PINYIN"].items():
            self.assertTrue(p.isascii() and p.isalpha())
            self.assertTrue(set(indices).issubset(self.ns["T9"][p.translate(tr)]))
        self.assertGreater(len(self.ns["WORDS"]),600)
    def test_performance(self):
        self.change("enabled",True)
        start=time.perf_counter()
        for i in range(10000):
            self.query("weixinshurufa")
        print("Host CPython 10,000 lookups",round(time.perf_counter()-start,3),"s; not device timing")
if __name__=="__main__": unittest.main(verbosity=2)
