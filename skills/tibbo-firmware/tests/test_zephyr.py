"""Synthetic offline cases for the AppBlocks export profile."""
import json
from pathlib import Path
import tempfile
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import tibbo_zephyr as z

LINK="""-- Zephyr version: 4.2.99 (/ncs/v3.2.1/zephyr)
-- Board: tpp3g2, qualifiers: stm32
warning: stack usage might be 2048 bytes
warning: 'parsed_mac' may be used uninitialized
Memory region         Used Size  Region Size  %age Used
FLASH: 335196 B 1 MB
RAM: 124876 B 127 KB
"""
SAMPLES="STACK unused mid=300 low=800\nSTACK unused mid=900 low=460\nTLS peak=512 blocks=3\nTLS peak=901 blocks=4"
FIXED="""verified cards=5000 CRC_errors=0 payload_errors=0 lookup=OK
verified cards_b=5000 CRC_errors=0 payload_errors=0 lookup=OK
verified events=5000 CRC_errors=0 payload_errors=0 lookup=OK
PASS full=15000 open_per_row=1
PASS over-limit inserts rejected on all 3 tables
PASS replacement cards active=5000 physical=5000 all 5000 verified
PASS replacement cards_b active=5000 physical=5000 all 5000 verified
event replacements=15000 active=5000 physical=5126
PASS FIFO last 5000 event payloads, CRC_errors=0, maximum physical rows=5226
PASS drained and 2000 individual insert/ack pairs, active=0
PASS single outstanding head retained across out-of-order deletes and remount active=5000
PASS 300 simultaneous free slots reused in each card table
remount blocks=2359 of 3971 occupied=622776 free=425568
steady blocks=2397 of 3971 occupied=632808 free=415536
final blocks=2472 of 3971 occupied=652608 free=395736
"""

class TestAnalyzer(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)/"source"
        (self.root/"app/src").mkdir(parents=True)
        self.main=self.root/"app/src/main.cpp"
        self.main.write_text("int main(){}")
        (self.root/"app/CMakeLists.txt").touch()
        self.prj=self.root/"app/prj.conf"
        self.prj.write_text("CONFIG_MBEDTLS_HEAP_SIZE=32768\nCONFIG_MID_PRIORITY_WQ_STACK_SIZE=6144\n")
        self.log=self.root.parent/"build.log"
        self.log.write_text(LINK)
        self.samples=self.root.parent/"uart.txt"
        self.samples.write_text(SAMPLES)

    def test_link(self):
        b=z.linker(LINK)
        self.assertEqual(b["regions"]["RAM"]["remaining"],5172)
        self.assertEqual(b["regions"]["FLASH"]["capacity"],1048576)
        self.assertEqual(b["largest_frame_warning"],2048)
        self.assertEqual(b["maybe_uninitialized"],["parsed_mac"])
        self.assertEqual(b["ncs"],"v3.2.1")

    def test_truncated_last(self):
        self.assertNotIn("RAM",z.linker(LINK+"Memory region Used Size\nFLASH: 42 B 1 MB")["regions"])

    def test_link_failed(self):
        self.log.write_text(LINK+"ninja: build stopped\n")
        self.assertFalse(z.audit(self.root,build_log=self.log)["ok"])

    def test_overflow(self):
        self.log.write_text(LINK.replace("124876","130049"))
        self.assertIn("overflow_RAM",z.audit(self.root,build_log=self.log)["errors"])

    def test_margins(self):
        self.assertTrue(z.audit(self.root,build_log=self.log,min_ram=5172)["ok"])
        self.assertFalse(z.audit(self.root,build_log=self.log,min_ram=5173)["ok"])
        self.assertFalse(z.audit(self.root,min_ram=1)["ok"])

    def test_board(self):
        self.assertFalse(z.audit(self.root,board="tpp2g2",build_log=self.log)["ok"])
        self.prj.write_text('CONFIG_BOARD="tpp3g2"')
        self.assertFalse(z.audit(self.root,board="tpp2g2")["ok"])

    def test_samples(self):
        observed=z.observations(SAMPLES)
        self.assertEqual(observed["max_tls_payload"],901)
        self.assertEqual(observed["min_unused"],{"mid":300,"low":460})
        self.assertFalse(z.audit(self.root,runtime_log=self.samples,min_stack=301)["ok"])
        self.assertFalse(z.audit(self.root,min_stack=100)["ok"])

    def test_empty_samples(self):
        self.assertIsNone(z.observations("")["max_tls_payload"])
        self.assertFalse(z.audit(self.root,runtime_log=self.log,min_stack=1)["ok"])

    def test_tls_pool(self):
        self.samples.write_text("TLS peak=32768 blocks=2")
        self.assertFalse(z.audit(self.root,runtime_log=self.samples)["ok"])

    def test_generator(self):
        self.main.write_text("/****MAIN****/")
        self.assertFalse(z.audit(self.root)["ok"])

    def test_faked_tls(self):
        self.main.write_text('/* TLS_PEER_VERIFY_REQUIRED */\n// TLS_SEC_TAG_LIST\nputs("TLS_HOSTNAME");')
        r=z.audit(self.root,https=True)
        self.assertFalse(r["ok"])
        self.assertFalse(r["tls_signals"]["required"])

    def test_weak_mode(self):
        self.main.write_text("int v=TLS_PEER_VERIFY_NONE;")
        self.assertIn("weak_tls_peer_mode_present",z.audit(self.root,https=True)["errors"])

    def test_merged(self):
        self.log.write_text("CONFIG_MBEDTLS=y\n# CONFIG_MBEDTLS_SERVER_NAME_INDICATION is not set")
        self.assertIn("missing_merged_tls_settings",z.audit(self.root,https=True,config=self.log)["errors"])

    def test_max_only(self):
        self.prj.write_text("CONFIG_MBEDTLS_SSL_MAX_CONTENT_LEN=4096")
        self.assertIn("verify_in_out_after_preprocessing",z.audit(self.root,https=True)["warnings"])
        self.assertFalse(z.audit(self.root,strict=True)["ok"])

    def test_manifest(self):
        base=z.manifest(self.root)
        self.log.write_text(json.dumps(base))
        (self.root/"build").mkdir()
        (self.root/"build/autogen.c").touch()
        self.assertTrue(z.audit(self.root,baseline=self.log)["ok"])
        self.main.write_text("int main(){return 0;}")
        self.prj.unlink()
        (self.root/"app/new.c").touch()
        r=z.audit(self.root,baseline=self.log)
        self.assertEqual(r["diff"],{"modified":["app/src/main.cpp"],"removed":["app/prj.conf"],"added":["app/new.c"]})
        self.assertFalse(r["ok"])

    def test_fsdb_stock(self):
        r=z.fsdb("churn stop delete i=6033 status=-8")
        self.assertFalse(r["ok"])
        self.assertEqual(r["stop"]["reason"],"FSDB_ERR_NO_SPACE")

    def test_fsdb_fixed(self):
        self.assertTrue(z.fsdb(FIXED)["ok"])
        self.assertFalse(z.fsdb(FIXED.replace("622776","622775"))["ok"])

    def test_fsdb_crc_pending(self):
        for bad in (FIXED+"FAIL",FIXED.replace("CRC_errors=0","CRC_errors=1"),
                    FIXED.replace("single outstanding","missing"),FIXED.split("final")[0]):
            self.assertFalse(z.fsdb(bad)["ok"])
