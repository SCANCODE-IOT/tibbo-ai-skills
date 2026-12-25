"""Synthetic tests of local G2 build contracts, image checks and monitor generation."""
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import tibbo_g2 as g
import tibbo_zephyr as z

RAW=struct.pack("<II",0x20020000,0x08008209)+b"\xfe\xe7"
class Launcher(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.export=self.home/"export"
        self.out=self.home/"out"
        app=self.export/"app"
        (app/"src").mkdir(parents=True)
        (app/"CMakeLists.txt").write_text("# test only")
        (app/"prj.conf").touch()
        (app/"src/main.cpp").write_text("int main(){}")

    def build(self,**kwargs):
        return g.build(self.export,"tpp3g2",self.out,**kwargs)

    def fake(self,bad=None):
        def execute(args,**kw):
            self.assertIn("-DFETCHCONTENT_FULLY_DISCONNECTED=ON",args)
            self.assertEqual(kw["env"]["GIT_ALLOW_PROTOCOL"],"file")
            dest=self.out/"zephyr"
            dest.mkdir()
            for name,data in {"zephyr.elf":b"\x7fELF","zephyr.bin":RAW,
                              "zephyr.dts":b"/ {};",".config":b'CONFIG_BOARD="tpp3g2"'}.items():
                if bad=="missing" and name=="zephyr.bin":
                    continue
                if bad==name:
                    data=b"bad"
                (dest/name).write_bytes(data)
            return subprocess.CompletedProcess(args,1 if bad=="exit" else 0)
        with patch.object(g.subprocess,"run",side_effect=execute):
            return self.build(execute=True,west=sys.executable)

    def test_raw(self):
        self.assertEqual(g.vectors(RAW)["reset"],"0x8008209")

    def test_bad_image(self):
        for img in (b"",RAW[:-1],b"\x7fELF"+RAW,b"\xff"*1048576,
                    struct.pack("<II",0x20020000,0x08008208)+RAW,
                    struct.pack("<II",0x20020001,0x08008209)+RAW,
                    struct.pack("<II",0x20020000,0x080082ff)+RAW):
            with self.assertRaises(ValueError):
                g.vectors(img)

    def test_plan_no_effect(self):
        with patch.object(g.subprocess,"run",side_effect=AssertionError):
            plan=self.build()
        self.assertFalse(plan["built"])
        self.assertFalse(plan["attempted"])
        self.assertEqual(plan["command"][1],"build")
        self.assertFalse(self.out.exists())

    def test_reject_stale(self):
        self.out.mkdir()
        with self.assertRaises(ValueError):
            self.build()
        with self.assertRaises(ValueError):
            g.build(self.export,"tpp3g2",self.export/"new")

    def test_no_west(self):
        r=self.build(execute=True,west=str(self.home/"absent"))
        self.assertEqual(r["errors"],["west_unavailable"])
        self.assertFalse(r["attempted"])

    def test_debug(self):
        self.assertFalse(self.build(debug=True)["ok"])
        (self.export/"app/debug.conf").touch()
        self.assertIn("-DEXTRA_CONF_FILE=debug.conf",self.build(debug=True)["command"])

    def test_simulated_west_success(self):
        r=self.fake()
        self.assertTrue(r["built"])
        self.assertEqual(len(r["artifacts"]),4)

    def test_wrong_board(self):
        self.assertIn("wrong_board",self.fake(".config")["errors"])

    def test_no_bin(self):
        self.assertFalse(self.fake("missing")["built"])

    def test_bad_bin(self):
        self.assertIn("invalid_g2_raw",self.fake("zephyr.bin")["errors"])

    def test_bad_elf(self):
        self.assertIn("invalid_elf",self.fake("zephyr.elf")["errors"])

    def test_west_exit(self):
        self.assertFalse(self.fake("exit")["built"])

    def test_west_timeout(self):
        with patch.object(g.subprocess,"run",side_effect=subprocess.TimeoutExpired("west",1)):
            self.assertIn("west_timeout",self.build(execute=True,west=sys.executable)["errors"])

    def test_switch(self):
        script=g.script(Path("trusted export"),30,True)
        self.assertIn("0x08008200",script)
        self.assertIn("0x08000000",script)
        self.assertIn("CreateSwitch",script)
        self.assertEqual(script.count("mdButton Press"),1)
        self.assertNotRegex(script,r"(?i)tap|tcp|bridge|https?:|socket|download|flash\.bin")
        self.assertNotIn("mdButton Press",g.script(self.home,10,False))

    def test_windows_short_path(self):
        folder = Path("C:/Users/RUNNER~1/AppData/Local/Temp/test")
        self.assertIn('"C:/Users/RUNNER~1/AppData/Local/Temp/test/uart.log"',
                      g.script(folder, 10, False))

    def test_escape(self):
        for path in ('bad;cmd','a"b','a\nb'):
            with self.assertRaises(ValueError):
                g.script(Path(path),1,False)
        for ms in (-1,0,60001):
            with self.assertRaises(ValueError):
                g.script(self.home,ms,False)

    def test_model_changed(self):
        (self.home/"tibbo_base.repl").write_text("invalid")
        with self.assertRaises(ValueError):
            g.stage_model(self.home,self.out)

    def test_state_copy(self):
        self.out.mkdir()
        g.stage_state(None,self.home)
        g.stage_state(self.home,self.out)
        (self.out/"eeprom.bin").write_bytes(b"test")
        self.assertEqual((self.home/"eeprom.bin").stat().st_size,2048)
        with self.assertRaises(ValueError):
            g.stage_state(self.out,self.home)

    def test_probe_counts(self):
        numbers=[0x54494235,8,1,255,0,64,0x54494235,15,0,0,0]
        log="TIBBO_PROBE_BEGIN\n"+"\n".join(f"0x{v:08X}" for v in numbers)
        self.assertTrue(g.probe_data(log,"dhcp",True)["ok"])
        self.assertFalse(g.probe_data(log,"dhcp",False)["ok"])
        with self.assertRaises(ValueError):
            g.probe_data(log[:-6],"dhcp",True)

    def test_stack_not_sampled(self):
        prefix=[0x54494235,0,0,255,0]
        for sample,valid in ((0xffffffff,False),(4096,False),(0,True)):
            values=prefix+[sample,0x54494235,0,0,0,0]
            log="TIBBO_PROBE_BEGIN\n"+"\n".join(f"0x{v:08X}" for v in values)
            self.assertEqual(g.probe_data(log,"off",False)["ok"],valid)

    def test_peer(self):
        script=g.script(self.home,25,False,services=True)
        self.assertIn("TIBBO_PEER_BEGIN",script)
        self.assertEqual(script.count("connector Connect sysbus.ethernet lan"),2)
        self.assertNotIn("fill.bin",script)
        self.assertNotIn("bridge Port",script)

    def test_reset_assignment(self):
        code=z.strip_c("float var_NETCP=0.0f; void factory(){var_NETCP=1;} // float NETCP=1;")
        self.assertEqual(z.netcp_signals(code),{"initializer":0,"declarations":1,"other_literal_writes":1})
        self.assertIsNone(z.netcp_signals("NETCP=1;")["initializer"])
        self.assertIsNone(z.netcp_signals("int NETCP=1; int NETCP=0;")["initializer"])
