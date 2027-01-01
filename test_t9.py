import json, os, unittest, ast
from pathlib import Path
BASE=Path(__file__).parent
P=Path(os.environ.get("CLINK_T9_FILE",str(BASE/"local-zh9-lab-v0.1.0.clinkplugin")))
plugin=json.loads(P.read_text(encoding="utf-8"))
MAP=str.maketrans("abcdefghijklmnopqrstuvwxyz","22233344455566677778889999")
MARK=str.maketrans("23456789","adgjmptw")
def code(pinyin): return pinyin.translate(MAP).translate(MARK)

class Test(unittest.TestCase):
    def setUp(self):
        self.host={"layout":"plugin-local-zh9-lab-zh9-lab-33-v1","before":"","selected":"","writes":[]}
        def setting(name):
            assert name=="layout"
            return self.host["layout"]
        def context():
            return {"before":self.host["before"],"selected":self.host["selected"]}
        def replace(n,value):
            self.host["writes"].append((n,value))
            self.host["before"]=self.host["before"][:-n]+value
        # Only documented host functions used by the runtime.
        self.ns={"setting":setting,"context":context,"replace":replace,
                 "layout":lambda *a,**kw: {"id":a[0],"name":a[1],**kw},
                 "layout_key":lambda glyph,**kw: {"glyph":glyph,**kw},
                 "text":lambda *a,**k:("text",a,k),"toggle":lambda *a,**k:("toggle",a,k),
                 "button":lambda *a,**k:("button",a,k),"vstack":lambda *a:("vstack",a)}
        exec(compile(plugin["source"],"plugin","exec"),self.ns)
        self.s=self.ns["initial"]()
        self.ns["on_field"]("default",self.s)
    def toggle(self,k,v=True): self.ns["on_action"](k,v,self.s)
    def key(self,k):
        self.host["before"]+=k
        self.ns["on_key"](k,self.s)
    def suggest(self,word):
        return self.ns["suggestions"](word,self.s)
    def query(self,pinyin):
        word=code(pinyin)
        self.host["before"]=word
        return self.suggest(word)
    def test_layout_geometry(self):
        l=self.ns["layouts"](self.s)[0]
        self.assertEqual(l["id"],"zh9-lab-33-v1")
        self.assertEqual([[k["glyph"] for k in row] for row in l["rows"]],
                         [["'","ABC","DEF"],["GHI","JKL","MNO"],["PQRS","TUV","WXYZ"],["⌫","→","⇧"]])
        self.assertEqual([k["action"] for k in l["rows"][3]],["delete","right","shift"])
        self.assertTrue(all(k["action"]=="insert" for row in l["rows"][:3] for k in row))
        # Stock numbers/space/return bottom row is inherited by Clink.
        self.assertNotIn("left",l); self.assertNotIn("right",l)
    def test_default_and_native_no_mutation(self):
        self.assertFalse(plugin["enabled"]); self.assertFalse(self.s["enabled"])
        self.key("ABC"); self.assertEqual(self.host["before"],"ABC"); self.assertEqual(self.host["writes"],[])
        self.assertEqual(self.query("nihao"),[])
        self.toggle("enabled")
        for layout in ["qwerty","chinese-pinyin-12-key","native-zh-T9","custom-other"]:
            self.host["layout"]=layout; self.host["before"]=""
            self.key("ABC")
            self.assertEqual(self.host["before"],"ABC")
            self.assertEqual(self.query("nihao"),[])
            self.assertIsNone(self.ns["correct"](code("nihao"),"test",self.s))
        self.assertEqual(self.host["writes"],[])
    def test_group_fold_exact(self):
        self.toggle("enabled")
        self.key("ABC");self.key("def");self.key("PQRS")
        self.assertEqual(self.host["before"].lower(),"adp")
        self.assertEqual([n for n,_ in self.host["writes"]],[3,3,4])
        self.host["before"]="prefix-not-group"
        self.ns["on_key"]("ABC",self.s)
        self.assertEqual(self.host["before"],"prefix-not-group")
        self.host["selected"]="selection"; self.key("ABC")
        self.assertTrue(self.host["before"].endswith("ABC"))
        self.assertEqual(len(self.host["writes"]),3)
    def test_exact_phrases(self):
        self.toggle("enabled")
        for p,w in [("zhongguo","中国"),("nihao","你好"),("weixinshurufa","微信输入法"),("putong","普通"),
                    ("jiejuewenti","解决问题"),("jintiantianqihenhao","今天天气很好")]:
            with self.subTest(p=p):
                self.assertIn(w,self.query(p))
        self.assertFalse(self.query("abcdefx"))
    def test_segmentation_no_tail_loss(self):
        self.toggle("enabled")
        self.ns["DICT"]={"23":["甲"],"234":["乙"],"45":["丙"]}
        self.host["before"]="adgj"
        self.assertEqual(self.suggest("adgj"),["甲丙"])
        self.host["before"]="adgm"
        self.assertEqual(self.suggest("adgm"),[])
        self.host["before"]="adgjw"
        self.assertEqual(self.suggest("adgjw"),[])
        self.host["before"]="ad'gj"
        self.assertEqual(self.suggest("ad'gj"),["甲丙"])
        self.assertEqual(self.suggest("gj"),[])  # Host partial word must not discard prefix
        self.toggle("combine",False); self.host["before"]="adgj"
        self.assertEqual(self.suggest("adgj"),[])
    def test_field_and_context_guard(self):
        self.toggle("enabled")
        for kind in ["password","search","number","email","url","phone","unknown",""]:
            self.ns["on_field"](kind,self.s); self.host["before"]=""
            self.key("ABC"); self.assertEqual(self.host["before"],"ABC")
            self.assertEqual(self.query("nihao"),[])
        self.assertEqual(self.host["writes"],[])
        self.ns["on_field"]("default",self.s)
        self.host["before"]="a"+code("nihao")
        self.assertEqual(self.suggest(code("nihao")),[])
    def test_calibration_explicit_custom(self):
        self.toggle("enabled"); self.host["layout"]="custom-random-id"
        self.toggle("calibrate")
        for key in ["ABC","DEF","GHI","JKL","MNO","PQRS","TUV","WXYZ"]: self.key(key)
        self.assertEqual(self.host["writes"],[])
        self.assertEqual(self.s["bound_layout"],"custom-random-id")
        self.assertFalse(self.s["calibrate"])
        self.host["before"]="";self.key("ABC")
        self.assertEqual(self.host["before"].lower(),"a")
        self.host["layout"]="custom-other";self.host["before"]="";self.key("ABC")
        self.assertEqual(self.host["before"],"ABC")
        self.toggle("unbind")
        self.assertEqual(self.s["bound_layout"],"")
    def test_calibration_never_native_or_partial(self):
        self.toggle("enabled"); self.host["layout"]="native-zh9";self.toggle("calibrate")
        for key in ["ABC","DEF","GHI","JKL","MNO","PQRS","TUV","WXYZ"]: self.key(key)
        self.assertEqual(self.s["bound_layout"],"")
        self.assertEqual(self.host["writes"],[])
        self.host["layout"]="custom-other"; self.host["before"]="";self.key("ABC");self.key("GHI")
        self.assertEqual(self.s["cal_step"],0)
        self.assertEqual(self.s["bound_layout"],"")
    def test_delete_space_return_no_rewrite(self):
        self.toggle("enabled")
        self.key("ABC"); self.key("DEF"); self.host["before"]=self.host["before"][:-1] # native delete
        self.assertEqual(self.host["before"].lower(),"a")
        self.key(" ");self.key("\n")
        self.assertTrue(self.host["before"].endswith(" \n"))
        self.assertEqual(len(self.host["writes"]),2)
        self.assertIs(self.ns["correct"]("ad",None,self.s),False)
        self.toggle("enabled",False)
        self.assertIsNone(self.ns["correct"]("ad",None,self.s))
    def test_context_opt_in(self):
        self.toggle("enabled"); self.host["before"]="我觉得"
        self.assertEqual(self.suggest(""),[])
        self.toggle("context_hint");self.assertEqual(self.suggest(""),["可以"])
        self.host["selected"]="我";self.assertEqual(self.suggest(""),[])
        self.assertNotIn("我觉得",str(self.s))
    def test_no_network_no_raw_log(self):
        self.assertNotIn("network",plugin)
        source=plugin["source"]
        self.assertLess(len(source.encode()),64000);self.assertLess(len(P.read_bytes()),66000)
        tree=ast.parse(source)
        self.assertFalse(any(isinstance(node,(ast.Import,ast.ImportFrom)) for node in ast.walk(tree)))
        self.toggle("enabled");self.toggle("diagnostics")
        self.query("nihao")
        self.assertEqual(self.s["counts"]["hit"],1)
        self.assertNotIn(code("nihao"),str(self.s))
        self.assertIsNotNone(self.ns["settings"](self.s))
if __name__=="__main__": unittest.main(verbosity=2)
