#!/usr/bin/env python3
"""Local-only G2 build and Renode launcher. No device, host TAP, bridge listener or upload."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

import tibbo_zephyr as z

BASE = 0x08008200
BOARDS = ("tpp2g2", "tpp3g2")
# Known G2 model files from the offline tide-proxy distribution, without executing its manager.
MODEL = {
    "tibbo_base.repl": "911634837f5664d111c39c6ec41725e17bfaaeee0a1a00decb0e8ec1cde824fa",
    "tibbo_g2.repl": "3105659dd376efb89dfd79886cd8f996ec115d25d220d4f91af4c39c687f1a50",
    "peripherals/TibboSim.cs": "c7b78fae623623011341f6678666904786578c5a4a3d39b2641359cc29db1866"
}
STATE = {"eeprom.bin":2048, "at45.bin":4096*264}

def sha(data):
    return hashlib.sha256(data).hexdigest()

def vectors(data):
    if not 10 <= len(data) <= 0x08100000-BASE:
        raise ValueError("Invalid G2 application size")
    sp, pc = struct.unpack_from("<II",data)
    if not (0x20000000 < sp <= 0x20020000 and sp % 8 == 0):
        raise ValueError("Expected initial G2 MSP in SRAM")
    if not (pc & 1 and BASE+8 <= (pc & ~1) <= BASE+len(data)-2):
        raise ValueError("Expected Thumb reset handler in raw G2 app at 0x08008200")
    return {"msp":hex(sp),"reset":hex(pc),"base":hex(BASE),"bytes":len(data),"sha256":sha(data)}

def executable(value):
    resolved=shutil.which(str(value))
    if not resolved:
        raise ValueError("Missing executable: "+str(value))
    p=Path(resolved).resolve()
    if os.name=="nt" and p.suffix.lower()!=".exe":
        raise ValueError("Expected native executable")
    return str(p)

def new_dir(path):
    out=Path(path).resolve()
    out.mkdir(parents=True,exist_ok=False)
    return out

def build(source,board,out,execute=False,west="west",debug=False,timeout=900):
    if board not in BOARDS or timeout<=0:
        raise ValueError("Expected a G2 board and positive timeout")
    root=Path(source).resolve(strict=True)
    out=Path(out).resolve()
    if out==root or root in out.parents or out.exists():
        raise ValueError("Use a new build folder outside the export")
    review=z.audit(root,board=board)
    args=[west,"build","./app","-b",board,"--build-dir",str(out),"--no-sysbuild",
          "--","-DFETCHCONTENT_FULLY_DISCONNECTED=ON","-DFETCHCONTENT_UPDATES_DISCONNECTED=ON"]
    if debug:
        args.append("-DEXTRA_CONF_FILE=debug.conf")
    result={"scope":"local-build","source_digest":review["source_digest"],"command":args,
            "attempted":False,"built":False,"errors":review["errors"],"ok":False}
    if debug and not (root/"app/debug.conf").is_file():
        result["errors"].append("missing_debug_conf")
    if result["errors"]:
        return result
    if not execute:
        result.update(scope="plan",ok=True)
        return result
    # Explicit opt-in is required. Trusted CMake/west code can execute commands.
    try:
        args[0]=executable(west)
    except ValueError:
        result["errors"].append("west_unavailable")
        return result
    new_dir(out)
    env=dict(os.environ,GIT_ALLOW_PROTOCOL="file",GIT_TERMINAL_PROMPT="0",PIP_NO_INDEX="1")
    result["attempted"]=True
    log=out/"tibbo-local.log"
    with log.open("wb") as fd:
        try:
            run=subprocess.run(args,cwd=root,env=env,stdin=subprocess.DEVNULL,stdout=fd,
                               stderr=subprocess.STDOUT,timeout=timeout,check=False)
        except subprocess.TimeoutExpired:
            result["errors"].append("west_timeout")
            return result
    result["exit"]=run.returncode
    result["log_sha256"]=sha(log.read_bytes())
    result["linker"]=z.linker(z.read(log))
    if run.returncode or result["linker"]["failed"]:
        result["errors"].append("west_failed")
        return result
    directory=out/"zephyr"
    artifacts={}
    for name in ("zephyr.bin","zephyr.elf","zephyr.dts",".config"):
        item=directory/name
        if not item.is_file() or item.is_symlink() or item.resolve().parent!=directory.resolve() or not item.stat().st_size:
            result["errors"].append("missing_or_invalid_"+name)
        else:
            artifacts[name]=sha(item.read_bytes())
    result["artifacts"]=artifacts
    if result["errors"]:
        return result
    config=z.kconfig(z.read(directory/".config"))
    if config.get("CONFIG_BOARD","").strip('"')!=board or result["linker"]["board"] not in (board,None):
        result["errors"].append("wrong_board")
    if (directory/"zephyr.elf").read_bytes()[:4]!=b"\x7fELF":
        result["errors"].append("invalid_elf")
    try:
        result["image"]=vectors((directory/"zephyr.bin").read_bytes())
    except ValueError:
        result["errors"].append("invalid_g2_raw")
    result["ok"]=result["built"]=not result["errors"]
    return result

def stage_model(src,out):
    for name,digest in MODEL.items():
        data=(Path(src)/name).read_bytes()
        if sha(data)!=digest:
            raise ValueError("Unreviewed Renode model file: "+name)
        dest=out/"model"/name
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)

def stage_state(state,out):
    for name,size in STATE.items():
        data=(Path(state)/name).read_bytes() if state else b"\xff"*size
        if len(data)!=size:
            raise ValueError("Unexpected backing file size: "+name)
        (out/name).write_bytes(data)
    if state:
        mode=Path(state)/"at45.bin.mode"
        if mode.exists():
            if mode.read_bytes() not in (b"binary",b"default"):
                raise ValueError("Bad AT45 mode")
            shutil.copyfile(mode,out/mode.name)

def script(out,ms,press,probe=False,zero_default=False,services=False):
    # All monitor inputs are fixed or checked. No user-supplied scripts.
    if not isinstance(ms,int) or not 1<=ms<=60000:
        raise ValueError("Use 1..60000 ms of simulated time")
    folder=out.as_posix()
    # Windows TEMP can use 8.3 components such as RUNNER~1.
    if not re.fullmatch(r"(?:[\w .:/-]|(?<=\w)~(?=[0-9]))+",folder):
        raise ValueError("Choose a simple output path")
    lines=["include @model/peripherals/TibboSim.cs",'emulation CreateSwitch "lan"']
    for name in (("peer","device") if probe or services else ("device",)):
        file="peer" if name=="peer" else "app"
        lines.extend([f'mach create "{name}"',"machine LoadPlatformDescription @model/tibbo_g2.repl",
          "connector Connect sysbus.ethernet lan",f"sysbus LoadBinary @{file}.bin 0x08008200",
          f"sysbus LoadBinary @{file}.vectors 0x08000000","cpu VectorTableOffset 0x08008200",
          "gpioPortB.mdButton Release"])
        if name=="peer":
            lines.append("sysbus WriteDoubleWord 0x20000100 43")
        else:
            lines.extend([f'eeprom BackingFile "{folder}/eeprom.bin"',
                          f'spi1.at45 BackingFile "{folder}/at45.bin"',
                          f'usart3 CreateFileBackend "{folder}/uart.log"'])
            if probe:
                lines.append("sysbus LoadBinary @fill.bin 0x2001f000")
                lines.append("sysbus WriteDoubleWord 0x2000011c 0xffffffff")
            if probe and zero_default:
                lines.append("sysbus WriteDoubleWord 0x20000118 1")
            if not probe:
                lines.append('eeprom InitMac "02:00:00:00:00:02"')
    def advance(duration):
        lines.append('emulation RunFor "%.3f"'%(duration/1000))
    advance(ms)
    if press:
        lines.append("gpioPortB.mdButton Press")
        advance(5 if probe else 100)
        lines.append("gpioPortB.mdButton Release")
        advance(5 if probe else ms)
    if probe:
        lines.append('echo "TIBBO_PROBE_BEGIN"')
        for index in (1,0):
            lines.append("mach set "+str(index))
            for offset in range(4,24,4):
                lines.append("sysbus ReadDoubleWord "+hex(0x20000100+offset))
            if index==1:
                lines.append("sysbus ReadDoubleWord 0x2000011c")
    elif services:
        lines.extend(['echo "TIBBO_PEER_BEGIN"',"mach set 0",
                      "sysbus ReadDoubleWord 0x20000104","sysbus ReadDoubleWord 0x20000108"])
    lines.append('echo "TIBBO_RENODE_DONE"')
    return "\n".join(lines)+"\n"

def probe_data(log, expected, press):
    sections=log.split("TIBBO_PROBE_BEGIN")
    if len(sections)!=2:
        raise ValueError("Missing probe marker")
    numbers=[int(x,16) for x in re.findall(r"(?m)^\s*(0x[0-9a-fA-F]{8})\s*$",sections[1])]
    if len(numbers)!=11 or numbers[0]!=0x54494235 or numbers[6]!=0x54494235:
        raise ValueError("Unexpected probe registers")
    watermark=numbers.pop(5)
    net=expected=="dhcp"
    valid=(numbers[1]==(8 if net else 0) and numbers[6]==(15 if net else 0)
           and numbers[2]==int(net and press) and numbers[4]==0 and numbers[9]==0 and watermark<4096)
    return {"ok":valid,"device_stage":numbers[1],"peer_stage":numbers[6],
            "md_edges":numbers[2],"saved_on_entry":numbers[3],"probe_stack_touched":watermark,
            "errors":numbers[4]+numbers[9]}

def run(image,model,renode,out,ms=200,press=False,state=None,timeout=90,probe=None,zero_default=False,services=None):
    if timeout<=0:
        raise ValueError("Timeout must be positive")
    data=Path(image).read_bytes()
    info=vectors(data)
    exe=executable(renode)
    output=Path(out).resolve()
    commands=script(output,ms,press,probe is not None,zero_default,bool(services))
    new_dir(output)
    stage_model(model,output)
    stage_state(state,output)
    (output/"app.bin").write_bytes(data)
    (output/"app.vectors").write_bytes(data[:8])
    if probe:
        (output/"fill.bin").write_bytes(b"\xa5"*4096)
    if services or probe:
        peer=Path(services).read_bytes() if services else data
        vectors(peer)
        (output/"peer.bin").write_bytes(peer)
        (output/"peer.vectors").write_bytes(peer[:8])
    (output/"boot.resc").write_text(commands,encoding="utf-8")
    (output/"local.config").write_text("[general]\nhistory-path = "+str(output/"history")+"\n",encoding="utf-8")
    result={"scope":"renode-probe" if probe else "renode-raw", "image":info,"isolated_switch":True,
            "md_requested":press,"restored":bool(state),"ok":False,"ran":False}
    args=[exe,"--console","--plain","--disable-gui","--config",str(output/"local.config"),
          "-e","include @boot.resc"]
    log=output/"renode.log"
    with log.open("wb") as fd:
        try:
            completed=subprocess.run(args,input=b"quit\n",cwd=output,stdout=fd,
                                     stderr=subprocess.STDOUT,timeout=timeout)
        except subprocess.TimeoutExpired:
            result["error"]="renode_timeout"
            return result
    text=z.read(log)
    result["warnings"]=text.count("[WARNING]")
    result["exit"]=completed.returncode
    version=re.search(r"Renode, version ([\d.]+)",text)
    result["renode"]=version[1] if version else None
    if completed.returncode or "TIBBO_RENODE_DONE" not in text or re.search(
            r"\[(?:ERROR|FATAL)\]|Could not (?:execute|tokenize)|There was an error|Unhandled exception|CPU abort|CPU fault|HardFault",text,re.I):
        result["error"]="renode_failed"
        return result
    result["ran"]=True
    result["state_sha256"]={k:sha((output/k).read_bytes()) for k in STATE}
    if probe:
        result["probe"]=probe_data(text,probe,press)
        result["ok"]=result["probe"]["ok"]
    else:
        result["ok"]=True
        if services:
            parts=text.split("TIBBO_PEER_BEGIN")
            values=re.findall(r"(?m)^\s*(0x[0-9a-fA-F]{8})\s*$",parts[-1])
            if len(parts)!=2 or len(values)!=2 or int(values[0],16)!=0x54494235:
                raise ValueError("Invalid service peer, use the matching suite.py compile output")
            mask=int(values[1],16)
            result["peer_sha256"]=sha(peer)
            result["responses_prepared"]={name:bool(mask&(1<<i)) for i,name in
                                           enumerate(("offer","ack","sntp","dns"))}
    uart=output/"uart.log"
    if uart.is_file():
        result["samples"]=z.observations(z.read(uart))
    return result

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    subs=parser.add_subparsers(dest="action",required=True)
    b=subs.add_parser("build")
    b.add_argument("source")
    b.add_argument("--board",choices=BOARDS,required=True)
    b.add_argument("--out",required=True)
    b.add_argument("--west",default="west")
    b.add_argument("--debug",action="store_true")
    b.add_argument("--execute",action="store_true",help="Run trusted local west/CMake in a prepared offline SDK")
    b.add_argument("--timeout",type=int,default=900)
    c=subs.add_parser("inspect")
    c.add_argument("image")
    r=subs.add_parser("run")
    r.add_argument("image")
    r.add_argument("--model",required=True)
    r.add_argument("--renode",default="renode")
    r.add_argument("--out",required=True)
    r.add_argument("--state")
    r.add_argument("--services",help="Raw service peer produced by tests/renode/suite.py compile")
    r.add_argument("--press",action="store_true")
    r.add_argument("--ms",type=int,default=200)
    r.add_argument("--timeout",type=int,default=90)
    options=vars(parser.parse_args(argv))
    action=options.pop("action")
    try:
        if action=="inspect":
            result=vectors(Path(options["image"]).read_bytes())
        elif action=="build":
            result=build(**options)
        else:
            result=run(**options)
        print(json.dumps(result,indent=2))
        return 0 if result.get("ok",True) else 1
    except (OSError,ValueError) as exc:
        print(str(exc),file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.exit(main())
