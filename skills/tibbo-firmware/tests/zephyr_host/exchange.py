"""Mbed TLS client and OpenSSL server over pipes only. Creates temporary test credentials."""
import argparse
import os
from pathlib import Path
import ssl
import subprocess
import tempfile
import threading

def run(client, openssl):
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        def cert(*args):
            subprocess.run([openssl,*args],cwd=tmp,check=True,stdout=subprocess.DEVNULL,
                           stderr=subprocess.PIPE,timeout=30)
        for ca in ("ca","untrusted"):
            cert("req","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1",
                 "-nodes","-x509","-days","2","-keyout",ca+".key","-out",ca+".pem",
                 "-subj","/CN="+ca,"-addext","basicConstraints=critical,CA:TRUE")
        cert("req","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1","-nodes",
             "-keyout","leaf.key","-out","leaf.csr","-subj","/CN=unit.test")
        (tmp/"leaf.ext").write_text("subjectAltName=DNS:unit.test\nbasicConstraints=CA:FALSE\n"
                                    "extendedKeyUsage=serverAuth\n",encoding="ascii")
        cert("x509","-req","-in","leaf.csr","-CA","ca.pem","-CAkey","ca.key","-set_serial","5",
             "-days","1","-extfile","leaf.ext","-out","leaf.pem")
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version=ctx.maximum_version=ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(tmp/"leaf.pem",tmp/"leaf.key")
        for host,ca,reason in (("unit.test","ca",0),("wrong.test","ca",4),("unit.test","untrusted",8)):
            sni=[]
            ctx.set_servername_callback(lambda obj,domain,context:sni.append(domain))
            incoming,outgoing=ssl.MemoryBIO(),ssl.MemoryBIO()
            server=ctx.wrap_bio(incoming,outgoing,server_side=True)
            data=b""
            with subprocess.Popen([str(Path(client).resolve()),str(tmp/(ca+".pem")),host],
                                  stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE) as proc:
                timer=threading.Timer(30,proc.kill)
                timer.start()
                try:
                    while True:
                        line=proc.stdout.readline()
                        if not line:
                            break
                        kind,size=line.split()
                        if kind==b"W":
                            incoming.write(proc.stdout.read(int(size)))
                            try:
                                server.do_handshake()
                                chunk=server.read(2048)
                                data+=chunk
                                if data.endswith(b"\r\n\r\n{}"):
                                    server.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\n")
                                    server.write(b"{}")
                            except ssl.SSLWantReadError:
                                pass
                            except ssl.SSLError:
                                if not reason:
                                    raise
                        elif kind==b"R":
                            block=outgoing.read(min(int(size),73))
                            proc.stdin.write(str(len(block)).encode()+b"\n"+block)
                            proc.stdin.flush()
                        else:
                            raise ValueError("Invalid protocol")
                    status=proc.wait(timeout=10)
                    info=proc.stderr.read().decode().strip()
                finally:
                    timer.cancel()
                    if proc.poll() is None:
                        proc.kill()
            if sni!=[host]:
                raise RuntimeError("Unexpected SNI "+str(sni)+" "+info)
            if reason:
                if status!=2 or data or "flags=" not in info or not int(info.split("flags=")[-1]) & reason:
                    raise RuntimeError("Wrong validation outcome: "+info)
                print("PASS rejected",host,ca,"before POST, flags",reason)
            else:
                if status or data!=b"POST /check HTTP/1.1\r\nHost: unit.test\r\nContent-Type: application/json\r\nContent-Length: 2\r\n\r\n{}":
                    raise RuntimeError("Invalid POST or TLS failure: "+info)
                print("PASS SNI",host,"POST",len(data),"bytes, split response",info)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("client")
    p.add_argument("--openssl",default="openssl")
    run(**vars(p.parse_args()))
