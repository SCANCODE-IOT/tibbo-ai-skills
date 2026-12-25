"""Offline export and TLS tests using synthetic data, never the API."""
import base64
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import ab_api
import ab_tool

TLS=ROOT.parent/"tibbo-firmware/tests/tls"


class Export(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.data=(TLS/"test-ca.der").read_bytes()
        self.buffer={"type":"Buffer","data":list(self.data)}

    def test_api_roundtrip(self):
        files=[{"name":"/ca.der","contents":self.buffer},{"name":"sub/test.bin","contents":{"type":"Buffer","data":[0,128,255]}},
               {"name":"main.tbs","contents":"a\r\nb\n"},{"name":"project.tpr","contents":{"key":"value"}}]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ab_api.export_files(files,self.root),[])
        self.assertEqual((self.root/"ca.der").read_bytes(), self.data)
        self.assertEqual((self.root/"sub/test.bin").read_bytes(), b"\x00\x80\xff")
        self.assertEqual((self.root/"main.tbs").read_bytes(), b"a\r\nb\n")
        self.assertEqual(json.loads((self.root/"project.tpr").read_text()),{"key":"value"})

    def test_reject(self):
        for bad in ([256], [-1], [True], [], "x", None):
            with self.assertRaises(ValueError):
                ab_api.export_files([{"name":"ca.der","contents":{"type":"Buffer","data":bad}}],self.root)
        for name in ("../escape", "/../file", "C:\\file","//host/file", "test.der"):
            with self.assertRaises(ValueError):
                ab_api.export_files([{"name":name,"contents":"x"}],self.root)
        self.assertEqual(list(self.root.iterdir()),[])

    def test_templates(self):
        with contextlib.redirect_stdout(io.StringIO()):
            found=ab_api.export_files([{"name":"app/CMakeLists.txt","contents":"a\n/****MAIN****/"}],self.root)
        self.assertEqual(found,["app/CMakeLists.txt:2"])

    def test_project(self):
        project=self.root/"project.json"
        binary=self.root/"test.tpc"
        node={"ID":"test", "CERTIFICATEFILE":"ca.der\n"+base64.b64encode(self.data).decode()}
        data={"runtime":"tios","features":[{"id":"node_http","settings":node}]}
        with contextlib.redirect_stdout(io.StringIO()), patch.object(ab_api,"call",side_effect=AssertionError("network")):
            for content,expected in [(self.data,0),(b"empty",1)]:
                project.write_text(json.dumps(data),encoding="utf-8")
                binary.write_bytes(content)
                self.assertEqual(ab_tool.tls_tools(["tls-project",str(project),"--tpc",str(binary)]),expected)
            node["CERTIFICATEFILE"]="ca.der\n!"
            project.write_text(json.dumps(data),encoding="utf-8")
            self.assertEqual(ab_tool.tls_tools(["tls-project",str(project)]),2)
            self.assertEqual(ab_tool.tls_tools(["tls","hello",str(TLS/'g2-hello-1.bin')]),1)

    def test_wrong_board(self):
        project = self.root/"project.json"
        project.write_text('{"device":"TPP2W(G2)","features":[]}', encoding="utf-8")
        binary = self.root/"app.tpc"
        binary.write_bytes(b"\x00TPP3W(G2)-4.02\x00" + self.data)
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            ab_tool.tls_tools(["tls-project", str(project), "--tpc", str(binary)])
        self.assertEqual(caught.exception.code, 2)


if __name__=="__main__":
    unittest.main()
