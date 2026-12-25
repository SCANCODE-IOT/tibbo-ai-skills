"""Synthetic generator cases. No customer export required."""
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
import ab_zephyr as z
import ab_tool

def item(kind,**opts):
    return {"id":kind,"settings":opts}

def table(name,cols):
    return item("tbl_table",NAME=name,STRUCT="T",MAXRECORDS=5000,
                FIELDS=[item("tbl_field",NAME=name,FIELDTYPE=kind,P2=size) for name,kind,size in cols])

class TestProject(unittest.TestCase):
    def setUp(self):
        self.rows=[table("cards",[("card","S",16)]),table("cards_b",[("card","S",16)]),
                   table("events",[("eid","S",12),("ts","S",20),("dir","F",8),("card","S",16)])]
        self.partition=item("flash_partition",MOUNT_POINT="/lfs",SIZE="1048576")
        self.device=item("flash_device",BUILTINID="at45db081e",PARTITIONS=[self.partition])
        self.project={"device":"TPP3W(G2)","runtime":"zephyr","features":[
            item("tbl",ENABLED="1",TABLES=self.rows),item("flash_devices",FLASH_DEVICES=[self.device])]}

    def test_capacity(self):
        st=z.inspect(self.project,reserve=4096)["storage"]
        self.assertEqual(st["logical_bytes"],567720)
        self.assertEqual(st["usable"],1048344)
        self.assertEqual(st["remainder"],232)
        self.assertEqual(sum(r["segments"] for r in st["rows"]),68)
        self.assertEqual([r["record_bytes"] for r in st["rows"]],[25,25,63])

    def test_layout(self):
        row=z.estimate(self.rows[0]["settings"],8448)
        text="struct __attribute__((packed)) cards_row {uint32_t id; char card[17];};"
        self.assertTrue(z.schema_matches(row,text))
        self.assertFalse(z.schema_matches(row,text.replace("17","16")))

    def test_envelope(self):
        self.project["runtime"]="tios"
        with self.assertRaises(ValueError):
            z.inspect(self.project)

    def test_overflow(self):
        self.partition["settings"]["SIZE"]=568000
        self.assertFalse(z.inspect(self.project,reserve=4096)["ok"])

    def test_unknown(self):
        self.rows[0]["settings"]["FIELDS"][0]["settings"]["FIELDTYPE"]="?"
        st=z.inspect(self.project)["storage"]
        self.assertIsNone(st["logical_bytes"])

    def test_bad_geometry(self):
        for opts in ({"reserve":-1},{"segment":0},{"page":0},{"segment":1},{"build_log":"x"}):
            with self.assertRaises(ValueError):
                z.inspect(self.project,**opts)

    def test_different_chip(self):
        self.device["settings"]["BUILTINID"]="other"
        self.assertIsNone(z.inspect(self.project)["storage"]["usable"])
        self.assertEqual(z.inspect(self.project,page=256)["storage"]["usable"],1048576)

    def test_secrets(self):
        self.project["features"].append(item("node_http",URL="{{secret}}",CERTIFICATEFILE="testdata"))
        r=z.inspect(self.project,https=True)
        self.assertIn("resolve_dynamic_http_url",r["warnings"])
        self.assertIn("verify_tls_in_exported_code",r["warnings"])
        self.assertNotIn("secret",json.dumps(r))
        self.assertNotIn("testdata",json.dumps(r))

    def test_board(self):
        self.assertFalse(z.inspect(self.project,board="tpp2g2")["ok"])
        self.assertFalse(z.inspect(self.project,strict=True)["ok"])

    def test_examples(self):
        for p in (Path(__file__).resolve().parents[1]/"examples").glob("*.json"):
            d=ab_tool.load(p)
            if d.get("runtime")=="zephyr":
                self.assertTrue(z.inspect(d)["ok"],p.name)
