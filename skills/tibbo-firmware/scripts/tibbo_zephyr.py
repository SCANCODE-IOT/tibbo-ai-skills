#!/usr/bin/env python3
"""Offline review of a local AppBlocks Zephyr export. Never executes project code."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys

def read(path):
    return Path(path).read_text(encoding="utf-8-sig", errors="replace")

def doctor():
    paths = {key: bool(os.getenv(key) and Path(os.environ[key]).is_dir())
             for key in ("ZEPHYR_BASE", "ZEPHYR_SDK_INSTALL_DIR")}
    tools = {key: bool(shutil.which(key)) for key in
             ("west", "cmake", "ninja", "dtc", "arm-zephyr-eabi-gcc", "zig", "cc", "renode")}
    return {"paths": paths, "tools_on_path": tools, "build_attempted": False}

def manifest(root):
    root = Path(root)
    if not root.is_dir():
        raise ValueError("Expected Zephyr source directory")
    result = {}
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", ".vscode", "__pycache__", "build")
                   and not d.startswith("build-") and not (Path(folder)/d).is_symlink()]
        for name in sorted(names):
            p = Path(folder)/name
            if p.is_symlink() or p.suffix.lower() in (".bin", ".hex", ".elf", ".log", ".o", ".pyc"):
                continue
            result[p.relative_to(root).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    if not result:
        raise ValueError("Empty source tree")
    return dict(sorted(result.items()))

def compare(base, current):
    return {k: sorted(v) for k,v in (
        ("added", current.keys()-base.keys()), ("removed", base.keys()-current.keys()),
        ("modified", {k for k in base.keys() & current.keys() if base[k]!=current[k]}))}

def linker(log):
    """Interpret GNU ld binary units. Keep only the final report, including truncated builds."""
    table = re.split(r"Memory region\s+Used Size", log)[-1]
    result = {}
    for name, used, u, size, s in re.findall(
            r"(?mi)^\s*(RAM|FLASH):\s*(\d+)\s*([KMG]?B)\s+(\d+)\s*([KMG]?B)\b", table):
        scale = {"B":1, "KB":1024, "MB":1048576, "GB":1073741824}
        a,b = int(used)*scale[u.upper()], int(size)*scale[s.upper()]
        result[name.upper()] = {"used":a, "capacity":b, "remaining":b-a}
    def last(pattern):
        found = re.findall(pattern,log,re.M|re.I)
        return found[-1] if found else None
    return {"regions": result, "board":last(r"(?:-- Board:|for board:)\s*([\w.-]+)"),
            "zephyr":last(r"-- Zephyr version:\s*([\d.]+)"),
            "ncs":last(r"/ncs/(v[\d.]+)/"),
            "failed": bool(re.search(r"(?mi)^\s*(?:FAILED:|ninja: build stopped|.*\berror:|.*overflowed by )",log)),
            "warnings":len(re.findall(r"warning:", log)),
            "maybe_uninitialized":sorted(set(re.findall(r"warning: ['‘](\w+)['’] may be used uninitialized",log))),
            "largest_frame_warning":max(map(int,re.findall(
                r"stack usage (?:is|might be) (\d+) bytes",log)), default=None)}

def observations(log):
    pairs = re.findall(r"STACK unused mid=(\d+) low=(\d+)",log)
    peaks = re.findall(r"\bTLS peak=(\d+) blocks=(\d+)",log)
    return {"stack_samples":len(pairs), "tls_samples":len(peaks),
            "min_unused":{name:min((int(pair[i]) for pair in pairs),default=None)
                          for i,name in enumerate(("mid","low"))},
            "max_tls_payload":max((int(p[0]) for p in peaks),default=None)}

def fsdb(log):
    """Validate the specific 3 x 5000 host test protocol, not arbitrary firmware."""
    stop = re.search(r"churn stop (\w+) i=(\d+) status=(-?\d+)",log)
    checkpoints = {}
    for stage,blocks,total,used,free in re.findall(
            r"(?m)^(remount|steady|final) blocks=(\d+) of (\d+) occupied=(\d+) free=(\d+)",log):
        checkpoints[stage] = dict(zip(("blocks","total","occupied","free"),map(int,(blocks,total,used,free))))
    passed = {k: bool(re.search(p,log,re.M)) for k,p in {
        "full":r"^PASS full=15000 open_per_row=1\b",
        "limits":r"^PASS over-limit inserts rejected on all 3 tables",
        "fifo":r"^PASS FIFO last 5000 event payloads, CRC_errors=0,",
        "churn":r"^event replacements=15000 active=5000 physical=\d+",
        "drain":r"^PASS drained and 2000 individual insert/ack pairs, active=0\b",
        "pending":r"^PASS single outstanding head retained across out-of-order deletes and remount active=5000\b",
        "batch":r"^PASS 300 simultaneous free slots reused in each card table"}.items()}
    for name in ("cards","cards_b","events"):
        passed[name]=bool(re.search("^verified "+name+r"=5000 CRC_errors=0 payload_errors=0 lookup=OK\b",log,re.M))
        if name!="events":
            passed["reuse_"+name]=bool(re.search("^PASS replacement "+name+
                r" active=5000 physical=5000 all 5000 verified",log,re.M))
    passed["geometry"] = set(checkpoints)=={"remount","steady","final"} and all(
        v["total"]==3971 and v["occupied"]==v["blocks"]*264 and
        v["occupied"]+v["free"]==3971*264 for v in checkpoints.values())
    failed = bool(re.search(r"(?mi)^.*(?:\bFAIL(?:ED)?\b|(?:CRC|payload)_errors=[1-9]|churn stop|FSDB_ERR_NO_SPACE)",log))
    return {"scope":"host-fsdb-3x5000", "checks":passed, "space":checkpoints,
            "stop": {"operation":stop[1],"replacements":int(stop[2]),"status":int(stop[3]),
                     "reason":"FSDB_ERR_NO_SPACE" if stop[3]=="-8" else "unknown"} if stop else None,
            "ok":not failed and all(passed.values())}

def strip_c(text):
    return re.sub(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'',
                  lambda m: " " if m[0][0]=="/" else '""', text, flags=re.S)

def kconfig(text):
    cfg = {}
    for line in text.splitlines():
        m = re.fullmatch(r"(CONFIG_\w+)=(.*)",line.strip())
        disabled = re.fullmatch(r"# (CONFIG_\w+) is not set",line.strip())
        if m:
            cfg[m[1]]=m[2].strip()
        elif disabled:
            cfg[disabled[1]]="n"
    return cfg

def netcp_signals(code):
    """Literal initializers only. Assignments in the reset handler are not startup defaults."""
    ident=r"(?:var_)?NETCP(?:_value)?"
    lit=r"([01])(?:\.0*)?[fFuU]?\s*;"
    decl=r"\b(?:float|double|int|bool|uint8_t|uint32_t|auto)\s+"+ident+r"\s*=\s*"+lit
    defs=re.findall(decl,code,re.I)
    all_writes=re.findall(r"\b"+ident+r"\s*=\s*"+lit,code,re.I)
    return {"initializer":int(defs[0]) if len(defs)==1 else None,
            "declarations":len(defs),"other_literal_writes":len(all_writes)-len(defs)}

def audit(root, *, config=None, build_log=None, runtime_log=None, baseline=None,
          board=None, https=False, strict=False, min_stack=0, min_ram=0):
    root = Path(root)
    if not root.is_dir() or min_stack<0 or min_ram<0:
        raise ValueError("Expected source directory and nonnegative margins")
    errors, warnings = [], []
    def content(rel):
        p=root/rel
        return read(p) if p.is_file() else ""
    files=manifest(root)
    sources=[k for k in files if k.endswith((".c",".cpp",".h",".hpp",".cc"))]
    raw="\n".join(content(k) for k in sources if k.startswith("app/"))
    code=strip_c(raw)
    http=strip_c(content("lib/http_queue/http_queue.c"))
    storage=strip_c(content("lib/fsdb/fsdb_ts.c"))
    if not (root/"app/CMakeLists.txt").is_file() or not (root/"app/prj.conf").is_file():
        errors.append("missing_app_build_inputs")
    if not any(k in files for k in ("app/src/main.cpp","app/src/main.c","app/src/main.cc")):
        errors.append("missing_main")
    if re.search(r"/\*{3,}\s*(?:MAIN|FEATURES|VARIABLES|INCLUDES|FUNCTIONS|EVENTS|DEFINES|INIT)\s*\*{3,}/",raw):
        errors.append("unexpanded_generator_marker")
    cfg=kconfig(read(config) if config else content("app/prj.conf"))
    def enabled(key):
        return cfg.get("CONFIG_"+key)=="y"
    def num(key):
        value=cfg.get("CONFIG_"+key,"")
        return int(value) if re.fullmatch(r"\d+",value) else None
    memory={name:num(key) for name,key in (
        ("mid","MID_PRIORITY_WQ_STACK_SIZE"),("low","LOW_PRIORITY_WQ_STACK_SIZE"),
        ("tls_pool","MBEDTLS_HEAP_SIZE"),("max_record","MBEDTLS_SSL_MAX_CONTENT_LEN"),
        ("fsdb_segment","FSDB_SEG_TARGET_BYTES"))}
    report={"scope":"offline-static","config":"merged" if config else "requested",
            "source_digest":hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
            "bytes":memory,"errors":errors,"warnings":warnings}
    report["netcp"]=netcp_signals(code)
    if report["netcp"]["initializer"]==0 and report["netcp"]["other_literal_writes"]:
        warnings.append("confirm_netcp_before_settings_load")
    boards=sorted({Path(k).parent.name for k in files if k.startswith("boards/tibbo/") and k.endswith("/board.yml")})
    report["board_definitions"]=boards
    configured=cfg.get("CONFIG_BOARD","").strip('"')
    if board and not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_./-]*",board):
        raise ValueError("Invalid board name")
    if board and (configured and configured!=board.split("/")[0] or
                  boards and board.startswith("tpp") and board.split("/")[0] not in boards):
        errors.append("board_definition_mismatch")
    if board and board in boards:
        report["build_plan_only"]=["west","build","./app","-b",board,"--build-dir","./build","--no-sysbuild"]
    if not config:
        warnings.append("prj_conf_only")
    if baseline:
        old=json.loads(read(baseline))
        if not isinstance(old,dict) or not old or not all(isinstance(v,str) and re.fullmatch("[0-9a-f]{64}",v) for v in old.values()):
            raise ValueError("Invalid source manifest")
        report["diff"]=compare(old,files)
        if any(report["diff"].values()):
            errors.append("source_drift")
    if not sources or not any(content(k).strip() for k in ("app/src/main.cpp","app/src/main.c","app/src/main.cc")):
        errors.append("empty_application")
    def present(text,pattern):
        return bool(re.search(pattern,text))
    tls_code=code+"\n"+http
    signals={
        "tls_kconfig":enabled("MBEDTLS"),"sni_kconfig":enabled("MBEDTLS_SERVER_NAME_INDICATION"),
        "date_kconfig":enabled("MBEDTLS_HAVE_TIME_DATE"),
        "hostname":present(tls_code,r"\b(?:zsock_)?setsockopt\s*\([^;]*\bTLS_HOSTNAME\s*,\s*(?!NULL\b|0\b)\w+"),
        "verify_option":present(tls_code,r"\b(?:zsock_)?setsockopt\s*\([^;]*\bTLS_PEER_VERIFY\s*,"),
        "required":present(tls_code,r"\bTLS_PEER_VERIFY_REQUIRED\b"),
        "ca":present(tls_code,r"\btls_credential_add\s*\([^;]*TLS_CREDENTIAL_CA_CERTIFICATE\b"),
        "tags":present(tls_code,r"\bTLS_SEC_TAG_LIST\b"),
        "set_clock":present(code,r"\b(?:sys_)?clock_settime\s*\("),
        "sntp":enabled("SNTP") and present(code,r"\bsntp_(?:query|simple)\s*\("),
        "clock_gate":present(code,r"if\s*\(\s*!\s*sntp_last_sync\s*\)\s*(?:\{\s*)?return\b")}
    for direction in ("IN","OUT"):
        key="MBEDTLS_SSL_"+direction+"_CONTENT_LEN"
        direct=re.findall(r"(?m)^\s*#\s*define\s+"+key+r"\s+(\d+)\b",code)
        memory[direction.lower()]=int(direct[-1]) if direct else num(key)
        signals[direction.lower()+"_assert"]=present(code,r"\b(?:static_assert|_Static_assert|BUILD_ASSERT)\s*\([^;]*\b"+key+r"\b")
    report["tls_signals"]=signals
    if https or "TLS_HOSTNAME" in tls_code or "TLS_PEER_VERIFY_" in tls_code or (enabled("MBEDTLS") and http):
        for key,value in signals.items():
            if not value:
                (errors if https and key in ("hostname","verify_option","required","ca","tags") else warnings).append("check_"+key)
        if present(tls_code,r"\bTLS_PEER_VERIFY_(?:NONE|OPTIONAL)\b"):
            errors.append("weak_tls_peer_mode_present")
        if not memory["in"] or not memory["out"]:
            warnings.append("verify_in_out_after_preprocessing")
        if https and config and not all(signals[k] for k in ("tls_kconfig","sni_kconfig","date_kconfig")):
            errors.append("missing_merged_tls_settings")
    report["probes"]={"stacks":"k_thread_stack_space_get(" in code,
                      "tls_peak":"mbedtls_memory_buffer_alloc_max_get(" in code}
    report["fsdb_signals"]={"card_reuse":"access_reuse_card(" in storage,
                            "trim_events":"access_trim_events(" in storage,
                            "check_slot":"access_check_slot(" in storage}
    if storage:
        warnings.append("confirm_fsdb_churn_on_host")
    if memory["tls_pool"] and not report["probes"]["tls_peak"]:
        warnings.append("tls_peak_probe_not_seen")
    if (memory["mid"] or memory["low"]) and not report["probes"]["stacks"]:
        warnings.append("stack_probe_not_seen")
    if build_log:
        link=report["linker"]=linker(read(build_log))
        if link["failed"] or not link["regions"]:
            errors.append("failed_or_missing_link_report")
        if board and link["board"]!=board:
            errors.append("board_mismatch_or_missing")
        for region in ("RAM","FLASH"):
            entry=link["regions"].get(region)
            if not entry:
                warnings.append("missing_"+region)
            elif entry["remaining"]<0 or entry["capacity"]==0:
                errors.append("overflow_"+region)
            elif region=="RAM" and entry["remaining"]<min_ram:
                errors.append("below_ram_budget")
        if link["largest_frame_warning"]:
            warnings.append("inspect_stack_call_chain")
        if link["maybe_uninitialized"]:
            warnings.append("inspect_uninitialized")
    elif min_ram:
        errors.append("missing_link_report")
    if runtime_log:
        obs=report["samples"]=observations(read(runtime_log))
        if not obs["stack_samples"]:
            warnings.append("missing_stack_samples")
        for name,value in obs["min_unused"].items():
            if value is not None and (value==0 or value<min_stack or
                                      (memory[name] is not None and value>memory[name])):
                errors.append("invalid_or_low_stack_"+name)
        if obs["max_tls_payload"] is None:
            warnings.append("missing_tls_samples")
        elif memory["tls_pool"] and obs["max_tls_payload"]>=memory["tls_pool"]:
            errors.append("tls_payload_at_or_over_pool")
    if min_stack and not report.get("samples",{}).get("stack_samples"):
        errors.append("missing_stack_samples")
    report["ok"]=not errors and not (strict and warnings)
    return report

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action",required=True)
    sub.add_parser("doctor")
    sub.add_parser("manifest").add_argument("root")
    sub.add_parser("fsdb").add_argument("log")
    p=sub.add_parser("audit")
    p.add_argument("root")
    for option in ("config","build-log","runtime-log","baseline","board"):
        p.add_argument("--"+option)
    for option in ("https","strict"):
        p.add_argument("--"+option, action="store_true")
    for option in ("min-stack","min-ram"):
        p.add_argument("--"+option,type=int,default=0)
    opts=vars(parser.parse_args(argv))
    action=opts.pop("action")
    try:
        if action=="manifest":
            output=manifest(**opts)
        elif action=="fsdb":
            output=fsdb(read(opts["log"]))
        elif action=="doctor":
            output=doctor()
        else:
            output=audit(**opts)
        print(json.dumps(output,indent=2))
        return 0 if output.get("ok",True) else 1
    except (OSError,ValueError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
