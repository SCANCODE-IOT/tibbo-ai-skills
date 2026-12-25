"""Offline TIDE integration. Only local generation, lint and tmake in temporary copies."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from tibbo_http_example import prepare
import tibbo_build as build
import tibbo_new as new
import tibbo_lint as lint


def generate(folder, board, language, libs, events):
    args = [str(folder), "--name", "sample", "--platform", board, "--language", language,
            "--events", events, "--resource", str(ROOT / "tests/tls/test-ca.der")]
    if libs:
        args += ["--libs", libs]
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        if new.main(args):
            raise ValueError(out.getvalue())


def check(folder, board, tide, report):
    problems, _ = lint.lint([str(folder)], platforms=str(tide/"Platforms"))
    errors = [item["message"] for item in problems if item["level"] == "error"]
    if errors:
        raise ValueError(errors[:4])
    for kind in ("debug", "release"):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = build.main([str(folder), "--local", "--jobs", "1", "--"+kind, "--json",
                             "--verify-resources", "--memory", "--out", str(folder/(kind+".tpc"))])
        result = json.loads(out.getvalue())
        failed = (rc or not result["ok"] or result["mode"] != "local" or result["platform"] != board
                  or result["debug"] != (kind == "debug") or not result["tpc_bytes"])
        if failed:
            raise ValueError(str(result.get("errors"))[:500])
        rows = result["local"]["resources"]
        for row in rows:
            if row["status"] != "ok":
                raise ValueError(row)
        if any(folder.glob("*.der")) and not rows:
            raise ValueError("unlisted DER")
        report.append({"case":folder.name, "board":board, "mode":kind, "language":result["language"],
                       "warnings":len(result["warnings"]), "size":result["tpc_bytes"], "resources":len(rows)})


def main(argv=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--all", action="store_true", help="also test installed platforms, libraries and all G2 events")
    cli.add_argument("--report", type=Path)
    cli.add_argument("--http-libraries", type=Path, help="AppBlocks TiOS 2_01_05 libraries directory for recipe 28")
    args = cli.parse_args(argv)
    tide = build.tide_dir()
    if not tide:
        cli.error("local Windows TIDE required")
    report, failures = [], []
    api = new.load("platform_api.json")
    boards = sorted(b for b in api["platforms"] if (tide/"Platforms"/b/(b+".tp")).is_file())
    engine = build.tide_info(tide)["version"]
    libraries = [k for k,v in new.load("libraries.json")["libraries"].items() if v.get("supported")]
    with tempfile.TemporaryDirectory(prefix="tide-local-") as tmp:
        base = Path(tmp)
        for directory in sorted((ROOT/"recipes").iterdir()):
            if directory.name[:2] not in ("24","25","26","27","28","29","30"):
                continue
            http = directory.name == "28-https-library"
            if http and not args.http_libraries:
                print("skip recipe 28: provide --http-libraries")
                continue
            for board in ("TPP3W(G2)", "TPP2W(G2)"):
                folder = base/(directory.name+"-"+board)
                if http:
                    prepare(args.http_libraries, folder)
                else:
                    shutil.copytree(directory, folder)
                tpr = folder/"app.tpr"
                tpr.write_bytes(tpr.read_bytes().replace(b"TPP3W(G2)",board.encode("ascii")))
                try:
                    check(folder,board,tide,report)
                except (OSError,ValueError) as exc:
                    failures.append([folder.name,str(exc)])
        expected = 28 if args.http_libraries else 24
        if len(report) != expected:
            failures.append(["recipes",f"expected {expected} successful builds"])
        if args.all:
            reference = "TPP3W(G2)"
            cases = [(board, "", "on_sys_timer") for board in boards]
            cases.extend((reference,k,"on_sys_timer") for k in libraries)
            cases.extend((reference,k,"on_sock_event,on_button_pressed") for k in ("dhcp,dns,mqtt","settings,tables,sntp"))
            cases.append((reference,"",",".join(api["platforms"][reference]["events"])))
            for lang in ("basic","c"):
                for i,(board,libs,events) in enumerate(cases):
                    folder = base/(lang+"-"+str(i)+"-"+(libs or ("timer" if events=="on_sys_timer" else "events")))
                    try:
                        generate(folder,board,lang,libs,events)
                        check(folder,board,tide,report)
                    except (ValueError,OSError) as exc:
                        failures.append([folder.name,board,str(exc)])
    missing = sorted(set(api["platforms"])-set(boards))
    result = {"tide":engine, "skipped_recipes":[] if args.http_libraries else [28], "boards":boards, "not_installed":missing, "failures":failures, "builds":report}
    if args.report:
        args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print("TIDE %s: %d builds OK. Failed cases: %d" % (engine,len(report),len(failures)))
    for row in failures:
        print(row)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
