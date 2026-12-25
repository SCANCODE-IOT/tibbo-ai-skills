"""Offline TLS diagnostics for TiOS and AppBlocks. No network, Python 3.9+."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import ssl
import sys

MAX_BYTES = 262144
MAX_RECORDS = 256


class Incomplete(ValueError):
    pass


class Unsupported(ValueError):
    pass


class Cursor:
    def __init__(self, data):
        self.data = data
        self.pos = 0

    def left(self):
        return len(self.data) - self.pos

    def take(self, n):
        if self.left() < n:
            raise ValueError("invalid vector length")
        self.pos += n
        return self.data[self.pos-n:self.pos]

    def uint(self, n):
        return int.from_bytes(self.take(n), "big")

    def vector(self, n):
        return self.take(self.uint(n))


def dns_name(value):
    name = value.encode("idna").decode("ascii")
    if len(name) > 253 or not all(re.fullmatch(r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?", part)
                                  for part in name.split(".")):
        raise ValueError("expected a DNS name, no scheme, port or path")
    try:
        ipaddress.ip_address(name)
    except ValueError:
        return name
    raise ValueError("expected a DNS name, not an IP address")


def parse_body(body):
    c = Cursor(body)
    version = c.uint(2)
    if version not in (0x0301, 0x0302, 0x0303):
        raise Unsupported("unsupported ClientHello version")
    c.take(32)
    if len(c.vector(1)) > 32:
        raise ValueError("invalid session id")
    suites = c.vector(2)
    if not suites or len(suites) % 2:
        raise ValueError("invalid cipher suite list")
    if 0 not in c.vector(1):
        raise ValueError("missing null compression method")
    extensions = Cursor(c.vector(2) if c.left() else b"")
    if c.left():
        raise ValueError("trailing ClientHello bytes")
    ids = set()
    order = []
    name = None
    while extensions.left():
        eid = extensions.uint(2)
        value = extensions.vector(2)
        if eid in ids:
            raise ValueError("duplicate extension")
        ids.add(eid)
        order.append(eid)
        if eid != 0:
            continue
        block = Cursor(value)
        names = Cursor(block.vector(2))
        if block.left() or not names.left():
            raise ValueError("invalid server_name list")
        while names.left():
            if names.uint(1) != 0:
                raise Unsupported("unsupported server_name type")
            if name is not None:
                raise ValueError("duplicate host_name")
            name = dns_name(names.vector(2).decode("ascii"))
    return {"server_name": name, "extensions": order, "legacy_version": hex(version)}


def read_hello(read):
    """read(n) returns exactly n bytes or raises Incomplete. One initial ClientHello."""
    body = bytearray()
    total = 0
    for count in range(1, MAX_RECORDS + 1):
        header = read(5)
        if header[0] != 22 or header[1:3] not in (b"\x03\x01", b"\x03\x02", b"\x03\x03"):
            raise Unsupported("expected a plaintext TLS handshake record")
        n = int.from_bytes(header[3:], "big")
        if not 1 <= n <= 16384:
            raise ValueError("invalid record size")
        total += 5 + n
        if total > MAX_BYTES:
            raise Unsupported("input limit exceeded")
        body.extend(read(n))
        if body[0] != 1:
            raise Unsupported("expected ClientHello")
        if len(body) < 4:
            continue
        size = 4 + int.from_bytes(body[1:4], "big")
        if size > MAX_BYTES:
            raise Unsupported("handshake exceeds limit")
        if len(body) > size:
            raise ValueError("extra data after ClientHello")
        if len(body) == size:
            return dict(parse_body(body[4:]), records=count, bytes=total)
    raise Unsupported("record count limit exceeded")


def classify(read, expected=None):
    try:
        if expected is not None:
            expected = dns_name(expected)
        result = read_hello(read)
        name = result["server_name"]
        result["status"] = ("absent" if name is None else "present" if expected is None else
                            "match" if name == expected else "mismatch")
        result["expected"] = expected
        return result
    except (Incomplete, TimeoutError) as exc:
        return {"status": "incomplete", "detail": str(exc)}
    except Unsupported as exc:
        return {"status": "unsupported", "detail": str(exc)}
    except ValueError as exc:
        return {"status": "malformed", "detail": str(exc)}


def analyze(data, expected=None):
    stream = Cursor(data)

    def read(n):
        if stream.left() < n:
            raise Incomplete("truncated stream at byte %d" % len(data))
        return stream.take(n)

    result = classify(read, expected)
    if "records" in result and stream.left():
        return {"status": "unsupported", "detail": "expected only one ClientHello"}
    return result


def certificate(data, tpc=None):
    """Single DER envelope and OpenSSL X.509 decoding, not trust or expiry validation."""
    c = Cursor(data)
    if c.uint(1) != 48:
        raise ValueError("expected a binary DER SEQUENCE")
    size = c.uint(1)
    if size >= 128:
        n = size - 128
        if not 1 <= n <= 4:
            raise ValueError("invalid DER length")
        size = c.uint(n)
        if size < 128 or size.bit_length() <= 8 * (n - 1):
            raise ValueError("non-minimal DER length")
    if size != c.left():
        raise ValueError("DER length mismatch")
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=data)
    stats = ctx.cert_store_stats()
    if stats["x509"] != 1:
        raise ValueError("expected one X.509 certificate")
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "x509_ca": bool(stats["x509_ca"]), "embedded": None if tpc is None else data in tpc}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    hello = modes.add_parser("hello", help="one raw TLS ClientHello, possibly across records")
    hello.add_argument("file", type=Path)
    hello.add_argument("--expected", type=dns_name)
    cert = modes.add_parser("cert", help="DER and optional byte-for-byte .tpc inclusion")
    cert.add_argument("file", type=Path)
    cert.add_argument("--tpc", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.mode == "hello":
            with args.file.open("rb") as f:
                result = analyze(f.read(MAX_BYTES + 1), args.expected)
            code = {"match": 0, "present": 0, "absent": 1, "mismatch": 1}.get(result["status"], 2)
        else:
            result = certificate(args.file.read_bytes(), args.tpc.read_bytes() if args.tpc else None)
            code = int(result["embedded"] is False or not result["x509_ca"])
    except (OSError, ValueError) as exc:
        result, code = {"error": str(exc)}, 2
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    sys.exit(main())
