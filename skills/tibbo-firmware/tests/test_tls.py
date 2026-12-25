"""Local-only regression. Run with python -m unittest discover -s tests."""
import contextlib
import io
import json
from pathlib import Path
import socket
import ssl
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import tibbo_tls as tls
import tibbo_tls_receiver as receiver
import tibbo_build as build
import tibbo_lint as lint
import skills_update

HERE = ROOT / "tests" / "tls"
A, B = [(HERE / ("g2-hello-%d.bin" % n)).read_bytes() for n in (1, 2)]
CA = (HERE / "test-ca.der").read_bytes()


def positive():
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_2
    tx = ssl.MemoryBIO()
    state = ctx.wrap_bio(ssl.MemoryBIO(), tx, server_hostname="positive.g2.test")
    try:
        state.do_handshake()
    except ssl.SSLWantReadError:
        pass
    return tx.read()


def oracle(data):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    names = []
    def observe(sock, name, ctx):
        names.append(name)
        return ssl.ALERT_DESCRIPTION_USER_CANCELLED
    ctx.sni_callback = observe
    rx = ssl.MemoryBIO()
    state = ctx.wrap_bio(rx, ssl.MemoryBIO(), server_side=True)
    rx.write(data)
    try:
        state.do_handshake()
    except ssl.SSLError as exc:
        if exc.reason != "CALLBACK_FAILED":
            raise
    return names


def record(chunk):
    return b"\x16\x03\x03" + len(chunk).to_bytes(2, "big") + chunk


def replace_extensions(exts):
    body = A[9:52] + len(exts).to_bytes(2, "big") + exts
    return record(b"\x01" + len(body).to_bytes(3, "big") + body)


class TLS(unittest.TestCase):
    def test_synthetic_without_sni(self):
        for sample in A, B:
            result = tls.analyze(sample)
            self.assertEqual((result["bytes"], result["extensions"], result["status"]), (82, [13,10,11], "absent"))
            self.assertEqual(oracle(sample), [None])
        self.assertNotEqual(A[11:43], B[11:43])
        self.assertEqual(A[:11]+A[43:], B[:11]+B[43:])

    def test_openssl(self):
        data = positive()
        self.assertEqual(oracle(data), ["positive.g2.test"])
        self.assertEqual(tls.analyze(data)["status"], "present")
        self.assertEqual(tls.analyze(data, "positive.g2.test")["status"], "match")
        self.assertEqual(tls.analyze(data, "other.test")["status"], "mismatch")

    def test_all_prefixes(self):
        for data in (A, B, positive()):
            for end in range(len(data)):
                self.assertEqual(tls.analyze(data[:end])["status"], "incomplete")

    def test_fragmentation(self):
        for data in (A, positive()):
            for i in range(6,len(data)):
                result = tls.analyze(record(data[5:i])+record(data[i:]))
                self.assertEqual(result["records"], 2)
                self.assertEqual(result["status"], tls.analyze(data)["status"])

    def test_malformed(self):
        for exts in (b"\x00", b"\x00\x00\x00\x00", b"\x00\x00\x00\x02\x00\x00",
                     A[54:]*2, b"\x00\x00\x00\x06\x00\x04\x00\x00\x02a"):
            self.assertEqual(tls.analyze(replace_extensions(exts))["status"],"malformed")
        self.assertEqual(tls.analyze(replace_extensions(b""))["status"], "absent")
        self.assertEqual(tls.analyze(A+b"x")["status"],"unsupported")
        self.assertEqual(tls.analyze(A[:3]+b"\xff\xff")["status"],"malformed")
        self.assertEqual(tls.analyze(b"GET /")["status"],"unsupported")

    def test_der(self):
        self.assertTrue(tls.certificate(CA, b"header"+CA)["embedded"])
        self.assertFalse(tls.certificate(CA, CA[:-1])["embedded"])
        for bad in (b"", CA[:-1], CA+CA, b'{"type":"Buffer"}', b"\x30\x01\x00"):
            with self.assertRaises((ValueError,ssl.SSLError)):
                tls.certificate(bad)

    def test_receiver_offline(self):
        class Peer:
            def __init__(self,data):
                self.incoming=io.BytesIO(data)
            def settimeout(self,t):
                pass
            def recv(self,n):
                return self.incoming.read(min(1,n))
        self.assertEqual(receiver.receive(Peer(A), "one.test")["status"], "absent")
        self.assertEqual(receiver.receive(Peer(A[:-1]), "one.test")["status"],"incomplete")
        self.assertEqual(receiver.receive(Peer(positive()), "positive.g2.test")["status"],"match")

    def test_bind(self):
        for addr in ("0.0.0.0", "224.1.1.1", "192.0.2.1", "203.0.113.1", "::1"):
            with self.assertRaises(ValueError):
                receiver.local_address(addr)
        self.assertEqual(receiver.local_address("127.0.0.1"),"127.0.0.1")


class LocalBuild(unittest.TestCase):
    def test_candidate_precedes_release(self):
        order = ["2.7.0", "2.8.0-rc.1", "2.8.0-rc.2", "2.8.0"]
        keys = [skills_update.vtuple(x) for x in order]
        self.assertTrue(all(x < y for x,y in zip(keys,keys[1:])))

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)
        self.tpr = self.path / "test.tpr"
        self.tpr.write_text("[project]\nplatform=TPP3W(G2)\noutput=test.tpc\n",encoding="utf-8")

    def test_retry(self):
        calls = []
        def tmake(args, **kw):
            calls.append(args)
            if len(calls) == 1:
                return subprocess.CompletedProcess(args,1,b"Internal tmake error")
            (self.path/"test.tpc").write_bytes(b"new")
            return subprocess.CompletedProcess(args,0,b"Built")
        with patch.object(build.subprocess, "run", tmake):
            r=build.build_local(self.tpr,None,self.path,4,True,True)
        self.assertTrue(r["ok"])
        self.assertEqual([x[-1] for x in calls],["-j4","-j1"])
        self.assertTrue(all("-v" in x and "-m" in x for x in calls))
        self.assertEqual(len({x["log"] for x in r["attempts"]}),2)
        for x in r["attempts"]:
            self.assertTrue(Path(x["log"]).is_file())

    def test_no_retry_or_stale_output(self):
        (self.path/"test.tpc").write_bytes(b"old")
        for jobs, code, message in [(None,0,b""),(1,1,b"Internal tmake error"),(2,1,b"error C1013: bad")]:
            with patch.object(build.subprocess,"run",return_value=subprocess.CompletedProcess([],code,message)) as run:
                result=build.build_local(self.tpr,None,self.path,jobs)
                self.assertFalse(result["ok"])
                self.assertEqual(run.call_count,1)

    def test_offline(self):
        with patch.object(build,"post",side_effect=AssertionError("network")):
            self.assertIsNone(build.doctor_report(self.tpr,True)["cloud_reachable"])

    def test_platform(self):
        board="TPP3W(G2)"
        (self.path/board).mkdir()
        (self.path/board/(board+".tph")).write_text('include "..\\tls.tph"\n',encoding="utf-8")
        (self.path/"tls.tph").write_text("#if PLATFORM_ID=WM2000\nsyscall(911) sock.tlsinitfromarray(x)\n#endif\n",encoding="utf-8")
        for suffix in ("tbs","tc"):
            src = self.path/board/("sample."+suffix)
            src.write_text("sock.tlsinitfromarray(a,1)\n", encoding="utf-8")
            findings,_=lint.lint([str(src)],board,str(self.path))
            self.assertTrue(any("нет в выбранных" in str(f) for f in findings))
        with self.assertRaises(ValueError):
            lint.tls_declarations(self.path, "absent", lambda c: False)


if __name__=="__main__":
    unittest.main()
