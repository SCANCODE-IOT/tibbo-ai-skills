#!/bin/sh
# Build upload-ready skill packages: dist/<skill>.zip, each holding one <skill>/ folder with SKILL.md,
# and dist/tibbo-chat-pack.zip for web chats.
# Usage: sh tools/package.sh
set -eu
cd "$(dirname "$0")/.."
rm -rf dist && mkdir -p dist
for dir in skills/*/; do
  name=$(basename "$dir")
  [ -f "$dir/SKILL.md" ] || { echo "skip $name: no SKILL.md"; continue; }
  # the folder name must match the skill name in SKILL.md
  fm=$(sed -n 's/^name:[[:space:]]*//p' "$dir/SKILL.md" | head -1)
  [ "$fm" = "$name" ] || { echo "error: $dir has name '$fm' in SKILL.md" >&2; exit 1; }
  # Permit only known source formats and specific offline fixtures.
  stray=$(cd skills && find "$name" -type f ! -path '*/__pycache__/*' ! -name '*.pyc' ! -name '.DS_Store' \
          ! -path '*/tmp/*' \
          ! -name '*.md' ! -name '*.py' ! -name '*.json' ! -name '*.sh' ! -name '*.js' ! -name '*.svg' ! -name '*.png' \
          ! -name '*.tbs' ! -name '*.tbh' ! -name '*.tpr' ! -name '*.html' ! -name '*.txt' ! -name '*.tc' ! -name '*.th' ! -name '*.der' \
          ! -path 'tibbo-firmware/tests/renode/probe.c' ! -path 'tibbo-firmware/tests/renode/probe.ld' \
          ! -path 'tibbo-firmware/tests/zephyr_host/client.c' ! -path 'tibbo-firmware/examples/zephyr/diagnostics.hpp' \
          ! -path 'tibbo-firmware/tests/tls/g2-hello-[12].bin')
  [ ! -e "$dir/recipes/28-https-library/libraries" ] || { echo "Remove local HTTP libraries from the release tree" >&2; exit 1; }
  [ -z "$stray" ] || { echo "error: unexpected files in $dir: $stray" >&2; exit 1; }
  "${PYTHON:-python3}" - "$name" <<'PY'
from pathlib import Path
import sys
import zipfile

name = sys.argv[1]
with zipfile.ZipFile("dist/" + name + ".zip", "w", zipfile.ZIP_DEFLATED) as archive:
    for source in sorted((Path("skills") / name).rglob("*")):
        if not source.is_file() or {"__pycache__", "tmp"}.intersection(source.parts):
            continue
        if source.name in (".DS_Store", ".tibbo_build.json") or source.suffix in (".pyc", ".pdb", ".tpc"):
            continue
        archive.write(source, source.relative_to("skills"))
PY
  echo "dist/$name.zip  $(du -h "dist/$name.zip" | cut -f1)"
done
# chat pack for web chats without skills (ChatGPT, Gemini, Kimi, DeepSeek, GLM); checks its own limits
"${PYTHON:-python3}" tools/build_chat_pack.py
