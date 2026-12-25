"""TIDE scaffolds, dialect-specific lint, resources and diagnostic controls."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import tibbo_new as gen
import tibbo_lint as lint
import tibbo_build as build

BOARD = "TPP3W(G2)"
CA = ROOT/"tests/tls/test-ca.der"


class TIDE(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name)/"test files"
        self.tpr = self.dest/"demo.tpr"

    def generate(self,*args,code=0):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            rc = gen.main([str(self.dest),"--name","demo","--platform",BOARD,*args])
        self.assertEqual(rc,code,out.getvalue())

    def errors(self):
        return [r["message"] for r in lint.lint([str(self.dest)])[0] if r["level"]=="error"]

    def test_pure_c(self):
        self.generate("--language","c","--events","on_sock_event,on_button_pressed","--release")
        info, entries = build.parse_tpr(build.read_text(self.tpr))
        self.assertEqual(info["debug"],"off")
        self.assertEqual([f["type"] for f in entries],["c","cheader"])
        self.assertEqual(build.project_language(entries),"c")
        self.assertIn("enum pl_sock_state ",(self.dest/"main.tc").read_text())
        self.assertFalse((self.dest/"device.tbs").exists())
        self.assertFalse(self.errors())

    def test_basic_default(self):
        self.generate("--events","on_sock_event,on_button_pressed,on_sys_init")
        text=(self.dest/"main.tbs").read_text()
        self.assertEqual(text.count("sub on_sys_init("),1)
        self.assertIn("newstate as pl_sock_state",text)
        self.assertFalse(self.errors())

    def test_bridge(self):
        self.generate("--language","c","--libs","dhcp,mqtt")
        info, entries=build.parse_tpr(build.read_text(self.tpr))
        self.assertEqual(build.project_language(entries),"mixed")
        self.assertIn('#includeb "bridge.tbh"',(self.dest/"global.th").read_text())
        self.assertIn("fw_on_sock_event(",(self.dest/"main.tc").read_text())
        self.assertIn("mqtt_sock_event(",(self.dest/"device.tbs").read_text())
        self.assertFalse(self.errors())
        with self.assertRaises(ValueError):
            build.build_node(self.tpr,True,"unreachable")

    def test_resources(self):
        second=self.dest.parent/"sample.bin"
        second.write_bytes(b"\x00\xff\xfe\x00\r\n")
        self.generate("--language","c","--resource",str(CA),"--resource",str(second))
        entries=build.parse_tpr(build.read_text(self.tpr))[1]
        self.assertEqual(second.read_bytes(),(self.dest/second.name).read_bytes())
        audit=build.resource_report(self.tpr,entries,b"prefix"+CA.read_bytes())
        self.assertEqual([r["status"] for r in audit],["ok","not_found"])
        (self.dest/CA.name).write_bytes(b"broken")
        self.assertEqual(build.resource_report(self.tpr,entries,b"broken")[0]["status"],"invalid")

    def test_bad_arguments(self):
        for args in [("--language","cpp"),("--language",),("--platform","x"),("--lang","c"),
                     ("--events","on_bad_event"),("--resource","missing.der"),
                     ("--resource",str(CA),"--resource",str(CA))]:
            self.generate(*args,code=2)
            self.assertFalse(self.dest.exists())

    def test_tpr_mismatch(self):
        self.generate("--language","c")
        self.tpr.write_bytes(self.tpr.read_bytes().replace(b"type=cheader",b"type=header"))
        self.assertTrue(any("type=cheader" in e for e in self.errors()))

    def test_c_events_and_methods(self):
        self.generate("--language","c")
        main=self.dest/"main.tc"
        main.write_text('void on_sys_init() {\n sock.connect(5);\n sock.rxlen=0;\n}\n'
                        'void on_sock_event(int n) {}\nvoid on_fake_event() {}\n'
                        'void on_sys_init() {}\n',encoding="utf-8")
        errors="\n".join(self.errors())
        for key in ["sock.connect","sock.rxlen","on_sock_event","on_fake_event","второй обработчик"]:
            self.assertIn(key,errors)
        main.write_text('void on_sys_init() {\n sys.debugprint("a,b"); /* sock.connect(1); */\n}\n',encoding="utf-8")
        self.assertFalse(self.errors())

    def test_mixed_duplicate(self):
        self.generate("--language","c","--libs","dns")
        with (self.dest/"device.tbs").open("a") as f:
            f.write("\nsub on_sys_init()\nend sub\n")
        self.assertTrue(any("второй обработчик" in e for e in self.errors()))

    def test_offline_guards(self):
        with patch.object(build,"post",side_effect=AssertionError("network")), \
             patch.object(build,"upload",side_effect=AssertionError("hardware")), \
             contextlib.redirect_stdout(io.StringIO()):
            for option in ("--cloud","--upload","--setup-node"):
                self.assertEqual(build.main(["--offline",option]),2)

    def test_hints(self):
        self.assertIn("тип",build.hint_for("'word': undeclared identifier","main.tc"))
        self.assertIn(".tph",build.hint_for("undeclared identifier 'PL_SST_EST_TLS_FAILED'"))
        self.assertIn("string",build.hint_for("invalid operator for this type","main.tc"))

    def test_recipe_defaults(self):
        for number in range(24,31):
            folder=next((ROOT/"recipes").glob(str(number)+"-*"))
            meta=json.loads((folder/"recipe.json").read_text(encoding="utf-8"))
            self.assertFalse(meta["hardware_tested"])
            c=meta["language"]=="Tibbo C"
            main=(folder/("main.tc" if c else "main.tbs")).read_text()
            if number <= 28:
                header=(folder/("global.th" if c else "global.tbh")).read_text()
                self.assertIn("#define LAB_ENABLED 0",header)
                self.assertIn("on_button_pressed",main)
                self.assertEqual((folder/"lab-ca.der").read_bytes(),CA.read_bytes())
                self.assertNotIn("tlsinit(0)",main)
            if number in (24,25):
                self.assertIn("sock.tlshandshake(domain)",main)
                self.assertNotIn("sock.tlssetdata",main)
            if number in (26,27):
                self.assertIn("sock.tlsgetdata",main)
                self.assertIn("PL_SST_EST_TLS",main)
            if number==28:
                self.assertIn("http_request(HTTP_GET",main)
                self.assertNotIn("sock.tlshandshake",main)
            if number>28:
                self.assertIn("sys.freebuffpages",main)
                self.assertNotIn("sock.connect",main)


if __name__=="__main__":
    unittest.main()
