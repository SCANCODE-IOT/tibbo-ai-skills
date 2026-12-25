"""Run one isolated Renode scenario matrix. Synthetic inputs only."""
import argparse
from pathlib import Path
import json
import re
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"scripts"))
import tibbo_g2 as g

def compile_probe(zig,out):
    src=Path(__file__).resolve().parent
    out=Path(out).resolve()
    if out.exists():
        raise ValueError("Choose a new raw output file")
    with tempfile.TemporaryDirectory() as work:
        elf=Path(work)/"probe.elf"
        subprocess.run([zig,"cc","-target","thumb-freestanding-eabi","-mcpu=cortex_m3",
                       "-nostdlib","-ffreestanding","-Oz","-fno-stack-protector",
                       "-Wl,-e,reset","-T",str(src/"probe.ld"),str(src/"probe.c"),"-o",str(elf)],check=True)
        subprocess.run([zig,"objcopy","-O","binary",str(elf),str(out)],check=True)
    return g.vectors(out.read_bytes())

def host_test(client,openssl):
    """The host process uses stdio. It is not a TCP stack in the emulated CPU."""
    run=subprocess.run([sys.executable,"-B",str(ROOT/"tests/zephyr_host/exchange.py"),
                        client,"--openssl",openssl],stdout=subprocess.PIPE,text=True,check=True,timeout=140)
    if (run.stdout.count("PASS SNI unit.test POST ")!=1 or
        run.stdout.count("PASS rejected")!=2 or "TLSv1.2" not in run.stdout):
        raise ValueError("Incomplete host TLS test")
    peaks=re.findall(r"TLS peak=(\d+) blocks=(\d+)",run.stdout)
    if len(peaks)!=1 or not 0<int(peaks[0][0])<32768:
        raise ValueError("Invalid host memory sample")
    return {"scope":"host-pipes","posts":1,"sni":True,"negative_cases":2,
            "payload_peak":int(peaks[0][0]),"peak_blocks":int(peaks[0][1])}

def check(image,model,renode,out,client=None,openssl="openssl"):
    out=g.new_dir(out)
    g.vectors(Path(image).read_bytes())
    # Byte 32 is a convention of this synthetic probe only.
    zero=out/"disabled"
    zero.mkdir()
    g.stage_state(None,zero)
    with (zero/"eeprom.bin").open("r+b") as fd:
        fd.seek(32)
        fd.write(b"\x00")
    scenarios=[
        ("zero_default",None,True,True,255,"off"),
        ("factory",None,False,True,255,"dhcp"),
        ("restart",out/"factory",True,False,1,"dhcp"),
        ("saved_off",zero,False,True,0,"off")]
    results={}
    posts=0
    for name,state,default_off,press,expected,network in scenarios:
        trial=g.run(image,model,renode,out/name,ms=40,press=press,state=state,
                    probe=network,zero_default=default_off)
        if not trial["ok"] or trial["probe"]["saved_on_entry"]!=expected:
            raise RuntimeError("Probe mismatch "+name+" "+str(trial))
        if name=="restart" and trial["state_sha256"]!=results["factory"]["state_sha256"]:
            raise RuntimeError("Unexpected change to backing files")
        trial["host_tls"]=None
        if client and trial["probe"]["md_edges"]==1:
            trial["host_tls"]=host_test(client,openssl)
            posts+=trial["host_tls"]["posts"]
        results[name]=trial
    if client and posts!=1:
        raise RuntimeError("Expected one host POST")
    return {"scope":"synthetic-renode-g2","runs":results,"posts_on_host":posts,"host_tested":bool(client),
            "guest_https_tested":False,"zephyr_tested":False}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    cmd=p.add_subparsers(dest="action",required=True)
    cc=cmd.add_parser("compile")
    cc.add_argument("--zig",default="zig")
    cc.add_argument("--out",required=True)
    run=cmd.add_parser("check")
    run.add_argument("image")
    run.add_argument("--model",required=True)
    run.add_argument("--renode",default="renode")
    run.add_argument("--out",required=True)
    run.add_argument("--client")
    run.add_argument("--openssl",default="openssl")
    args=vars(p.parse_args())
    fn=compile_probe if args.pop("action")=="compile" else check
    print(json.dumps(fn(**args),indent=2))
