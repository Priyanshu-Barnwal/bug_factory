#!/usr/bin/env bash
# Build a clean, shareable zip of PVS Bug Factory — NO secrets, NO logs.
# Run from anywhere: ./make-zip.sh   (writes to the parent of this package)
set -uo pipefail
HERE="$(cd "$(dirname "$0")/.." && pwd)"   # this script lives in tools/
PKG="$(basename "$HERE")"           # should be "pvs_bug_factory"
PARENT="$(dirname "$HERE")"
cd "$PARENT"

OUT="pvs_bug_factory_share.zip"
rm -f "$OUT"

# Exclude: personal secrets (.env, envs.yml, *.pem), runtime logs/transcripts
# (may contain env/DB details), the venv, git history, and caches.
zip -r -q "$OUT" "$PKG" \
  -x "$PKG/.env" \
     "$PKG/logs/*" \
     "$PKG/.venv/*" \
     "$PKG/.git/*" \
     "$PKG/*.pem" \
     "$PKG/*.bak" "$PKG/*.bak2" \
     "$PKG/webui/*.db" \
     "$PKG/*/__pycache__/*" \
     "$PKG/__pycache__/*" \
     "$PKG/*.pyc"

echo "Built $PARENT/$OUT"
echo "Contents (first 30):"
unzip -Z1 "$OUT" | head -30
echo "..."
echo
echo "Sanity check — these must NOT appear above: .env, *.pem, logs/*, .venv, webui/*.db"
echo
echo "──────────────────────────────────────────────────────────────"
echo " Tell the recipient (also in README.md → Quick start / Web UI):"
echo "   1. unzip $OUT && cd $PKG"
echo "   2. setup:   python3 bugfactory.py setup    (Windows: setup.cmd)"
echo "   3. start:   python3 bugfactory.py ui       (Windows: run-ui.cmd)  → http://127.0.0.1:8765"
echo "──────────────────────────────────────────────────────────────"
