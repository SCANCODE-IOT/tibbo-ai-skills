import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ab_ram
import ab_zephyr


def example():
    return """
    enum class Deferred : uint8_t {Sync};
    K_MSGQ_DEFINE(app_cmd_msgq, sizeof(Deferred), 4, 4);
    static void enqueue_sync_command() {
        const Deferred msg = Deferred::Sync;
        if(k_msgq_put(&app_cmd_msgq,&msg,K_MSEC(100))) {}
    }
    enqueue_sync_command();
    k_msgq_get(&app_cmd_msgq,&msg,K_NO_WAIT);
    if(msg==Deferred::Sync)cmd_SYNC("");
    using CardNumber=etl::string<16>;
    etl::string<20> ev_ts="";
    etl::string<12> sent_eid="";
    string r_ack="";
    var_r_ack_set([&]{string s="";s+=json_value;return s;}());
    if(r_ack==sent_eid){}
    float NETCP=1;
    read_cb(cb_arg,&NETCP,sizeof(NETCP));
    """ + "".join(f'CardNumber {k}{i}="";' for k in ("rd_card", "last_card") for i in range(1, 5))


class AuditTests(unittest.TestCase):
    def test_pattern(self):
        self.assertEqual(ab_ram.inspect(example())["review"], [])

    def test_changes(self):
        for old, new in (("Sync};", "Sync,More};"), ("NETCP=1", "NETCP=0"), ("read_cb", "skip"),
                         ("<16>", "<17>"), ("json_value", "json_value.substr(0,12)"),
                         ("cmd_SYNC", "skip"), ("k_msgq_get", "skip"), ("<12>", "<8>")):
            self.assertTrue(ab_ram.inspect(example().replace(old, new))["review"], old)
        self.assertTrue(ab_ram.inspect(example()+"k_msgq_put(&app_cmd_msgq,&x,t);")["review"])

    def test_fingerprint(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            source = root/"app"/"src"
            source.mkdir(parents=True)
            (source/"main.cpp").write_text(example())
            project = root/"project.json"
            project.write_text('{"width":16}')
            expected = ab_ram.audit(root, project)["fingerprint"]
            self.assertFalse(ab_ram.audit(root, project, expected)["review"])
            project.write_text('{"width":20}')
            self.assertTrue(ab_ram.audit(root, project, expected)["review"])
            (source/"extra.c").write_text("app_cmd_msgq")
            self.assertTrue(ab_ram.audit(root)["review"])

    @unittest.skipUnless((Path(__file__).resolve().parents[2]/"tibbo-firmware/scripts/tibbo_ram.py").is_file(),
                         "requires sibling firmware skill")
    def test_project_board_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"report.json"
            p.write_text(json.dumps(dict(environment="pc", board="tpp3g2", runs=[
                dict(image="primary", seconds=1, signals=1, written=1, full=0, dropped=0,
                     initial=0, deleted=0, ack=0, final=1, capacity=2)])))
            def run(board):
                return ab_zephyr.g2(["demo", "ram", "load", str(p)],
                                    lambda _: dict(runtime="zephyr", device=board, features=[]))
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertIsNone(run("TPP3W(G2)"))
                with self.assertRaises(SystemExit):
                    run("TPP2W(G2)")
