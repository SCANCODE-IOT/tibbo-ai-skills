"""Build the portable client using local Zig and a local Mbed TLS 3.6.5 source tree."""
from pathlib import Path
import argparse
import subprocess

def compile_client(zig, root, output):
    lib = Path(root)
    src = sorted((lib/"library").glob("*.c"))
    if not src or "3.6.5" not in (lib/"include/mbedtls/build_info.h").read_text():
        raise ValueError("Expected Mbed TLS 3.6.5")
    args = [zig, "cc", "-std=gnu11", "-O1", "-I"+str(lib/"include"), "-I"+str(lib/"library"),
            "-I"+str(lib/"include/library"),
            "-DMBEDTLS_PLATFORM_MEMORY", "-DMBEDTLS_MEMORY_BUFFER_ALLOC_C", "-DMBEDTLS_MEMORY_DEBUG",
            "-DMBEDTLS_SSL_IN_CONTENT_LEN=4096", "-DMBEDTLS_SSL_OUT_CONTENT_LEN=4096",
            "-DMBEDTLS_SSL_MAX_CONTENT_LEN=4096", str(Path(__file__).with_name("client.c"))]
    args.extend(str(p) for p in src)
    import os
    if os.name=="nt":
        args += ["-lbcrypt", "-ladvapi32", "-lws2_32"]
    subprocess.run(args+["-o",output],check=True)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("zig")
    p.add_argument("root")
    p.add_argument("output")
    compile_client(**vars(p.parse_args()))
