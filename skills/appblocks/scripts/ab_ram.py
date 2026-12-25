"""Read-only inventory of a G2 access-control export. Never rewrite generated code."""
import argparse
import hashlib
import json
import re
from pathlib import Path


def compact(s):
    # Keep quoted strings intact. Unknown constructs must be reviewed manually.
    return re.sub(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*.*?\*/|\s+',
                  lambda m: m[0] if m[0].startswith('"') else '', s, flags=re.S)


def inspect(source):
    text = compact(source)
    raw = 'K_MSGQ_DEFINE(app_cmd_msgq,sizeof(structapp_cmd_msg),4,4);'
    reduced = 'K_MSGQ_DEFINE(app_cmd_msgq,sizeof(Deferred),4,4);'
    issues = []
    calls = text.count('k_msgq_put(&app_cmd_msgq,')
    reads = text.count('k_msgq_get(&app_cmd_msgq,&msg,K_NO_WAIT)')
    if not calls or reads != 1 or text.count('app_cmd_msgq') != calls+2:
        issues.append("unknown queue reference or consumer")
    if raw in text:
        profile = 'generated'
        pattern = ('structapp_cmd_msgcmd_msg={};stringcmd_data="";'
                   'static_assert(sizeof(cmd_msg.u.invoke.name)>=sizeof("SYNC"));'
                   'memcpy(cmd_msg.u.invoke.name,"SYNC",sizeof("SYNC"));'
                   'strncpy(cmd_msg.u.invoke.data,cmd_data.c_str(),sizeof(cmd_msg.u.invoke.data)-1);'
                   'cmd_msg.kind=APP_CMD_INVOKE;if(k_msgq_put(&app_cmd_msgq,&cmd_msg,K_MSEC(100))')
        sites = text.count(pattern)
        if sites != calls or 'strcmp(msg.u.invoke.name,"SYNC")==0' not in text:
            issues.append("unknown command, payload, callback or dispatch")
    elif reduced in text:
        profile = 'compact'
        sites = text.count('enqueue_sync_command();')
        if (calls != 1 or not sites or text.count('enqueue_sync_command') != sites+1 or
                'enumclassDeferred:uint8_t{Sync};' not in text or
                'constDeferredmsg=Deferred::Sync;if(k_msgq_put(&app_cmd_msgq,&msg,K_MSEC(100))' not in text
                or 'if(msg==Deferred::Sync)cmd_SYNC("");' not in text):
            issues.append("recheck reduced command type and dispatch")
    else:
        profile, sites = 'unknown', 0
        issues.append("unsupported queue definition")
    fields = [prefix+str(i) for prefix in ("rd_card", "last_card") for i in range(1, 5)]
    types = {k: "CardNumber" for k in fields}
    types.update(ev_ts="etl::string<20>", sent_eid="etl::string<12>")
    if profile == "compact" and "usingCardNumber=etl::string<16>;" not in text:
        issues.append("card width")
    for field, kind in types.items():
        required = kind if profile == "compact" else "string"
        if required+field+'="";' not in text:
            issues.append("review field " + field)
    if ('stringr_ack="";' not in text or 'if(r_ack==sent_eid)' not in text or
            'var_r_ack_set([&]{strings="";s+=json_value;returns;}());' not in text):
        issues.append("review full ACK path")
    if 'floatNETCP=1;' not in text or 'read_cb(cb_arg,&NETCP,sizeof(NETCP))' not in text:
        issues.append("check clean boot and saved NETCP override")
    return dict(profile=profile, sync_sites=sites, queue_writes=calls, queue_reads=reads,
                review=issues)


def audit(folder, project=None, expected=None):
    folder = Path(folder)
    main = folder / "app/src/main.cpp"
    result = inspect(main.read_text("utf-8-sig"))
    digest = hashlib.sha256()
    files = sorted(p for p in (folder / "app").rglob("*") if p.is_file() and
                   (p.suffix.lower() in {".c", ".cpp", ".cc", ".cxx", ".h", ".hpp", ".inc",
                                        ".conf", ".overlay", ".cmake", ".dts", ".dtsi"}
                    or p.name in ("CMakeLists.txt", "Kconfig")))
    for p in files:
        data = p.read_bytes()
        digest.update(p.relative_to(folder).as_posix().encode() + b"\0" + hashlib.sha256(data).digest())
        if p != main and (b"app_cmd_msgq" in data or b"enqueue_sync_command" in data):
            result["review"].append("external queue reference")
    if project:
        data = Path(project).read_bytes()
        if not isinstance(json.loads(data.decode("utf-8-sig")), dict):
            raise ValueError("expected project JSON object")
        digest.update(b"project\0"+hashlib.sha256(data).digest())
    result.update(files=len(files), fingerprint=digest.hexdigest(), project_included=bool(project))
    if expected is not None and result["fingerprint"] != expected:
        result["review"].append("export or project changed")
    result["status"] = "review" if result["review"] else "pattern_match_only"
    return result


def main(args=None):
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("export")
    cli.add_argument("--project")
    cli.add_argument("--expect", help="previously reviewed fingerprint")
    a = cli.parse_args(args)
    try:
        result = audit(a.export, a.project, a.expect)
    except (ValueError, OSError) as exc:
        cli.error(str(exc))
    print(json.dumps(result, indent=2))
    return int(bool(result["review"]))


if __name__ == "__main__":
    raise SystemExit(main())
