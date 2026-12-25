"""Synthetic ELF and journal fixtures, no toolchain required."""
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import tibbo_ram as ram


def fixture(p, size=640, board="tpp3g2", base=0x20000000, end=None):
    p.mkdir(exist_ok=True)
    (p / ".config").write_text(f'CONFIG_BOARD="{board}"\nCONFIG_SOC="test"\nCONFIG_SRAM_SIZE=1\n')
    (p / "zephyr.map").write_text(f"RAM {base:#x} 0x400 xw\n{base+size:#x} _image_ram_end = .\n"
                                   f"{size:#x} _image_ram_size = x\n")
    (p / "zephyr.bin").write_bytes(b"fixture")
    names = b"\0_image_ram_end\0_ZL24_k_fifo_buf_app_cmd_msgq\0"
    elf = bytearray(256)
    elf[:6] = b"\x7fELF\x01\x01"
    struct.pack_into("<H", elf, 18, 40)
    struct.pack_into("<I", elf, 32, 64)
    struct.pack_into("<HH", elf, 46, 40, 3)
    struct.pack_into("<10I", elf, 104, 0, 2, 0, 0, 192, 32, 2, 0, 0, 16)
    struct.pack_into("<10I", elf, 144, 0, 3, 0, 0, 256, len(names), 0, 0, 0, 0)
    struct.pack_into("<IIIBBH", elf, 192, 1, end or base+size, 0, 0, 0, 1)
    struct.pack_into("<IIIBBH", elf, 208, names.index(b"_ZL"), base, 4, 1, 0, 1)
    (p / "zephyr.elf").write_bytes(elf+names)
    (p / "manifest.json").write_text(json.dumps(ram.snapshot(p)))


class RamTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.a, self.b = Path(tmp.name)/"a", Path(tmp.name)/"b"
        self.doc = json.loads((HERE / "ram-results.json").read_text())
        self.run2 = self.doc["runs"][1]

    def test_compare(self):
        fixture(self.a)
        fixture(self.b, 500)
        pair = ram.compare(self.a, self.b)
        self.assertEqual(pair["saved"], 140)
        self.assertEqual(pair["after"]["free"], 524)
        self.assertEqual(pair["before"]["groups"]["commands"], 4)

    def test_reject_incompatible(self):
        fixture(self.a)
        for opts in (dict(board="tpp2g2"), dict(base=0x20002000), dict(size=1025), dict(end=1)):
            fixture(self.b, **opts)
            with self.assertRaises(ValueError):
                ram.compare(self.a, self.b)

    def test_manifest(self):
        for name in (".config", "zephyr.elf", "zephyr.map", "zephyr.bin"):
            fixture(self.a)
            (self.a/name).write_bytes(b"stale")
            with self.assertRaisesRegex(ValueError, "manifest mismatch"):
                ram.image(self.a)

    def test_full_is_not_lossless(self):
        self.assertEqual(ram.validate(self.doc)["runs"][1]["not_stored"], 107)
        with self.assertRaises((ValueError, KeyError)):
            ram.validate(self.doc, True)

    def test_reject_bad_evidence(self):
        for changes in (dict(full=True), dict(written=0), dict(ack=55), dict(final=5001),
                        dict(dropped=1, full=106), dict(pending=1), dict(reboot_crc=False),
                        dict(isolated=False), dict(queue_capacity=2, queue_peak=3),
                        dict(samples=[[20, 1], [10, 2]]), dict(complete=False), dict(ack_exact=False)):
            with self.assertRaises(ValueError):
                ram.check_run(dict(self.run2, **changes))

    def test_strict(self):
        self.doc["runs"] = [self.run2]
        self.run2.update(bin_sha256="b"*64, queue_peak=4, queue_capacity=64, pending=0,
                         samples=[[0, 0], [60, 120], [120, 240], [180, 360]], isolated=True,
                         complete=True, reboot_crc=True, ack_exact=True, ca_rejected=True, sntp_recovered=True)
        ram.validate(self.doc, True)
        for key in ("ca_rejected", "sntp_recovered", "complete", "tls_sessions", "samples"):
            with self.assertRaises((ValueError, KeyError)):
                ram.validate(dict(self.doc, runs=[dict(self.run2, **{key: False})]), True)
