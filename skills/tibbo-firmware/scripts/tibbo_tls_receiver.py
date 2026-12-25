"""Passive diagnostic receiver. One ClientHello per connection, no reply or disk capture."""
import argparse
import ipaddress
import json
import socket
import sys
import time
from tibbo_tls import classify, dns_name, Incomplete


def local_address(value):
    addr = ipaddress.IPv4Address(value)
    if not any(addr in ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8",
                                                        "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("specify one loopback or RFC1918 IPv4 address")
    return str(addr)


def receive(conn, expected, timeout=12):
    deadline = time.monotonic() + timeout

    def read(n):
        buf = bytearray()
        while len(buf) < n:
            left = deadline - time.monotonic()
            if left <= 0:
                raise Incomplete("timeout")
            conn.settimeout(left)
            try:
                part = conn.recv(n - len(buf))
            except (socket.timeout, ConnectionError) as exc:
                raise Incomplete(str(exc)) from exc
            if not part:
                raise Incomplete("peer closed early")
            buf.extend(part)
        return buf

    return classify(read, expected)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bind", type=local_address, required=True)
    p.add_argument("--board", type=local_address, required=True)
    p.add_argument("--port", type=int, default=443)
    p.add_argument("--expected", type=dns_name, nargs="+", required=True)
    args = p.parse_args(argv)
    if not 1 <= args.port <= 65535:
        p.error("port outside 1..65535")
    if args.bind.startswith("127.") != args.board.startswith("127."):
        p.error("both addresses must be loopback or both on the lab LAN")
    status = 0
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
            server.bind((args.bind, args.port))
            server.listen(1)
            server.settimeout(180)
            for name in args.expected:
                print("Waiting for", name, file=sys.stderr, flush=True)
                conn, peer = server.accept()
                with conn:
                    if peer[0] != args.board:
                        raise ValueError("unexpected peer")
                    result = receive(conn, name)
                print(json.dumps(result), flush=True)
                if result["status"] not in ("match", "absent", "mismatch"):
                    return 2
                if result["status"] != "match":
                    status = 1
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    return status


if __name__ == "__main__":
    sys.exit(main())
