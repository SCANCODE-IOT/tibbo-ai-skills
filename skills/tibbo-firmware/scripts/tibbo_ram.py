"""Offline Zephyr RAM comparison and load accounting. No device or network access."""
import argparse
import hashlib
import json
import re
import struct
import sys
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def groups(elf, start, end):
    """ELF32 little-endian ARM, unstripped. Count selected object symbols only."""
    require(elf[:6] == b"\x7fELF\x01\x01" and struct.unpack_from("<H", elf, 18)[0] == 40,
            "expected ELF32 little-endian ARM")
    offset, = struct.unpack_from("<I", elf, 32)
    step, count = struct.unpack_from("<HH", elf, 46)
    require(step == 40 and 0 < count and offset + step * count <= len(elf), "section table")
    sections = [struct.unpack_from("<10I", elf, offset + step*i) for i in range(count)]
    patterns = {
        "fields": r"(?:rd_card[1-4]|last_card[1-4]|ev_ts|sent_eid)",
        "commands": "_k_fifo_buf_app_cmd_msgq", "inputs": "_k_fifo_buf_input_event_msgq",
        "readers": r"T08_S\d+_wiegand_state", "tls": "_mbedtls_heap",
        "stacks": r"(?:mid_wq|low_wq|logging)_stack",
    }
    sizes = {}
    ranges = []
    limit = None
    for table in sections:
        if table[1] != 2:
            continue
        pos, size, link = table[4:7]
        require(table[9] == 16 and size % 16 == 0 and pos + size <= len(elf), "symbol table")
        strings = sections[link]
        require(strings[1] == 3 and sum(strings[4:6]) <= len(elf), "string table")
        names = elf[strings[4]:sum(strings[4:6])]
        for i in range(pos, pos + size, 16):
            ref, addr, n, info, _, section = struct.unpack_from("<IIIBBH", elf, i)
            if not section or not start <= addr <= end:
                continue
            name = names[ref:names.index(b"\0", ref)].decode("ascii", "replace")
            name = re.sub(r"^_ZL\d+", "", name)
            if name == "_image_ram_end":
                limit = addr
            if (info & 15) != 1 or not n:
                continue
            for key, pattern in patterns.items():
                if re.fullmatch(pattern, name):
                    require(addr+n <= end and all(addr+n <= lo or addr >= hi for lo, hi in ranges),
                            "overlapping or invalid symbol")
                    ranges.append((addr, addr+n))
                    sizes[key] = sizes.get(key, 0) + n
    require(limit == end, "ELF/MAP RAM end mismatch or stripped ELF")
    return sizes


def snapshot(root):
    files = {}
    for name in (".config", "zephyr.map", "zephyr.elf", "zephyr.bin"):
        data = (Path(root) / name).read_bytes()
        files[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    board = re.search(r'^CONFIG_BOARD="([^"]+)"', (Path(root) / ".config").read_text("utf-8"), re.M)
    require(board, "missing board")
    return dict(board=board[1], files=files)


def image(root):
    root = Path(root)
    manifest = json.loads((root / "manifest.json").read_text("utf-8-sig"))
    data = {}
    for name in (".config", "zephyr.map", "zephyr.elf", "zephyr.bin"):
        blob = (root / name).read_bytes()
        meta = manifest["files"][name]
        require(blob and hashlib.sha256(blob).hexdigest() == meta["sha256"]
                and len(blob) == meta["bytes"], "manifest mismatch: " + name)
        data[name] = blob
    cfg = dict(re.findall(r"^(CONFIG_\w+)=(.*)$", data[".config"].decode().replace("\r", ""), re.M))
    board = cfg["CONFIG_BOARD"].strip('"')
    require(board and board == manifest["board"] and cfg["CONFIG_SOC"], "board/SoC mismatch")
    layout = data["zephyr.map"].decode(errors="replace")

    def read(pattern):
        found = re.findall(pattern, layout, re.M)
        require(len(found) == 1, "missing or ambiguous RAM layout")
        return int(found[0], 16)

    start = read(r"^RAM\s+(0x\w+)")
    capacity = read(r"^RAM\s+0x\w+\s+(0x\w+)")
    end = read(r"^\s*(0x\w+)\s+_image_ram_end\s*=")
    used = read(r"^\s*(0x\w+)\s+_image_ram_size\s*=")
    require(capacity == int(cfg["CONFIG_SRAM_SIZE"], 0)*1024 and 0 < used <= capacity
            and start+used == end, "inconsistent single-bank RAM layout")
    return dict(board=board, soc=cfg["CONFIG_SOC"].strip('"'), origin=start, capacity=capacity,
                used=used, free=capacity-used, bin_bytes=len(data["zephyr.bin"]),
                bin_sha256=manifest["files"]["zephyr.bin"]["sha256"],
                groups=groups(data["zephyr.elf"], start, end)), cfg


def compare(before, after):
    a, ca = image(before)
    b, cb = image(after)
    for k in ("board", "soc", "origin", "capacity"):
        require(a[k] == b[k], "different " + k)
    changed = sorted(k for k in ca.keys() | cb.keys() if ca.get(k) != cb.get(k))
    diff = {k: a["groups"][k]-b["groups"][k] for k in sorted(a["groups"].keys() & b["groups"].keys())}
    saved = a["used"] - b["used"]
    return dict(before=a, after=b, config_changes=changed, saved=saved, group_savings=diff,
                outside_matched_groups=saved-sum(diff.values()))


def check_run(r):
    def number(key):
        value = r[key]
        require(type(value) is int and value >= 0, "invalid " + key)
        return value

    require(r["image"] in ("primary", "test-ca"), "image")
    require(number("seconds") and number("capacity"), "duration/capacity")
    require(number("signals") == number("written")+number("full")+number("dropped"), "input balance")
    require(number("initial")+r["written"]-number("deleted") == number("final")
            and max(r["initial"], r["final"]) <= r["capacity"], "journal balance")
    require(number("ack") == r["deleted"], "ACK/deletion mismatch")
    require(not r["full"] or r["initial"]+r["written"] >= r["capacity"], "impossible overflow")
    require(not r["dropped"] and ("pending" not in r or number("pending") == 0), "queue loss or unfinished")
    if "queue_peak" in r or "queue_capacity" in r:
        require(number("queue_peak") <= number("queue_capacity") and r["queue_capacity"], "queue")
    if "tls_sessions" in r:
        number("tls_sessions")
    for flag in ("reboot_crc", "complete", "isolated", "ack_exact", "ca_rejected", "sntp_recovered"):
        if flag in r:
            require(r[flag] is True, flag)
    if "samples" in r:
        require(isinstance(r["samples"], list) and r["samples"], "missing samples")
        previous = (-1, 0)
        for t, n in r["samples"]:
            require(type(t) is int and type(n) is int and t > previous[0] and n >= previous[1],
                    "model time/counter")
            previous = t, n
        require(previous == (r["seconds"], r["signals"]), "incomplete samples")
    return dict(image=r["image"], written=r["written"], not_stored=r["full"],
                status="journal_full" if r["full"] else "balanced")


def validate(doc, strict=False):
    require(doc["environment"] in ("renode", "pc", "appblocks-simulator", "cloud-adk", "hardware"),
            "unknown environment")
    require(isinstance(doc["board"], str) and doc["board"].strip()
            and isinstance(doc["runs"], list) and doc["runs"], "board/runs")
    results = [check_run(run) for run in doc["runs"]]
    if strict:
        require(doc["environment"] == "renode", "strict profile requires Renode")
        for r in doc["runs"]:
            require(re.fullmatch("[0-9a-f]{64}", r["bin_sha256"]), "image hash")
            require(r["complete"] and r["isolated"] and r["reboot_crc"], "incomplete run")
            require(r["signals"] and "pending" in r and "queue_peak" in r, "missing counters")
            samples = r["samples"]
            require(len(samples) >= 2 and samples[0] == [0, 0] and
                    all(b[0]-a[0] <= 60 for a, b in zip(samples, samples[1:])), "sampling gaps")
            if r["image"] == "test-ca":
                require(r["tls_sessions"] >= 2 and r["ack"] and r["ack_exact"] and
                        r["ca_rejected"] and r["sntp_recovered"], "missing network controls")
    return dict(environment=doc["environment"], board=doc["board"], runs=results)


def main(argv=None, board=None):
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    sub.add_parser("snapshot").add_argument("root")
    pair = sub.add_parser("compare")
    pair.add_argument("before")
    pair.add_argument("after")
    report = sub.add_parser("load")
    report.add_argument("report", type=Path)
    report.add_argument("--strict", action="store_true", help="require periodic Renode and control evidence")
    args = cli.parse_args(argv)
    try:
        if args.action == "snapshot":
            result = snapshot(args.root)
        elif args.action == "compare":
            result = compare(args.before, args.after)
        else:
            result = validate(json.loads(args.report.read_text("utf-8-sig")), args.strict)
        require(not board or result.get("before", result)["board"] == board, "project board mismatch")
        print(json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, IndexError, OSError, struct.error) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
