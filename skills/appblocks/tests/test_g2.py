from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import ab_tool
import ab_zephyr as ab

def feature(kind,**settings):
    return {"id":kind,"settings":settings}

class ColdStart(unittest.TestCase):
    def setUp(self):
        self.var=feature("variable",VARNAME="NETCP",DEFAULT="0")
        self.flag=feature("stg_setting",SETTINGID="NETCP",DEFAULT="1")
        self.project={"device":"TPP3W(G2)","runtime":"zephyr","features":[
            feature("global_vars",AUTOVARS=[self.var]),feature("stg",SETTINGS=[self.flag])]}

    def test_stg_not_start(self):
        r=ab.inspect(self.project,expect_dhcp=True)
        self.assertIn("netcp_defaults_differ",r["warnings"])
        self.assertIn("netcp_initial_zero",r["errors"])
        self.assertEqual(r["netcp"]["saved_value"],"unknown")

    def test_fixed(self):
        self.var["settings"]["DEFAULT"]="1"
        self.assertTrue(ab.inspect(self.project,expect_dhcp=True)["ok"])

    def test_static_allowed(self):
        self.assertTrue(ab.inspect(self.project)["ok"])

    def test_unknown(self):
        self.project["features"]=[]
        self.assertFalse(ab.inspect(self.project,expect_dhcp=True)["ok"])

    def test_export_controls(self):
        if not (ROOT.parent/"tibbo-firmware/scripts/tibbo_zephyr.py").exists():
            self.skipTest("Paired skill missing")
        self.var["settings"]["DEFAULT"]="1"
        with tempfile.TemporaryDirectory() as d:
            app=Path(d)/"app"
            (app/"src").mkdir(parents=True)
            (app/"CMakeLists.txt").touch()
            (app/"prj.conf").touch()
            (app/"src/main.cpp").write_text("float NETCP=0; void reset(){NETCP=1;}")
            r=ab.inspect(self.project,source=d,expect_dhcp=True)
            self.assertIn("netcp_export_differs",r["warnings"])
            self.assertIn("netcp_initial_zero",r["errors"])

    def test_board_guard(self):
        self.project["device"]="TPP2W(G3)"
        self.assertEqual(ab.g2(["p","build","export"],lambda _:self.project),2)

    def test_project_board(self):
        if not (ROOT.parent/"tibbo-firmware/scripts/tibbo_g2.py").exists():
            self.skipTest("Paired skill missing")
        sys.path.insert(0,str(ROOT.parent/"tibbo-firmware/scripts"))
        with patch("tibbo_g2.main",return_value=0) as cli:
            self.assertEqual(ab.g2(["p","build","export"],lambda _:self.project),0)
            self.assertEqual(cli.call_args.args[0][-2:],["--board","tpp3g2"])
            self.assertEqual(ab.g2(["p","build","export","--board","tpp2g2"],lambda _:self.project),2)
            self.assertEqual(cli.call_count,1)
