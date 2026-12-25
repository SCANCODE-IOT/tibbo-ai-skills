"""Prepare recipe 28 using only the required files from a local TiOS export."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil

TEMPLATE = Path(__file__).resolve().parents[1] / "recipes/28-https-library"


def prepare(libraries, out):
    if TEMPLATE in out.resolve().parents:
        raise ValueError("Choose a new project directory outside the template")
    checks = dict(re.findall(r"\| libraries/([\w./]+) \| .([0-9a-f]{64}). \|",
                             (TEMPLATE / "README.md").read_text(encoding="utf-8")))
    files = {}
    for name in ("dns", "http", "sock"):
        for suffix in ("tbh", "tbs"):
            rel = f"{name}/{name}.{suffix}"
            data = (libraries / rel).read_bytes()
            if hashlib.sha256(data).hexdigest() != checks.get(rel):
                raise ValueError(f"{rel}: expected AppBlocks TiOS 2_01_05, check version and line endings")
            files[rel] = data
    shutil.copytree(TEMPLATE, out, ignore=shutil.ignore_patterns("libraries", "*.tpc", "*.pdb", ".tibbo_build.json"))
    for rel, data in files.items():
        dest = out / "libraries" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("libraries", type=Path, help="directory containing dns, http and sock")
    cli.add_argument("out", type=Path, help="new project directory")
    args = cli.parse_args()
    try:
        prepare(args.libraries, args.out)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
