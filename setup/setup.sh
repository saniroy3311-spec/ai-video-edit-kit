#!/usr/bin/env bash
# One-command setup for macOS / Linux.
#   bash setup/setup.sh            core: venv + packages + models + skills
#   bash setup/setup.sh --tts      + offline AI voices
#   bash setup/setup.sh --ml       + .venv-ml (whisperX / pyannote, heavy)
#   bash setup/setup.sh --all | --check
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$KIT"
TTS=0; ML=0; CHECK=0
for a in "$@"; do case "$a" in --tts) TTS=1;; --ml) ML=1;; --all) TTS=1; ML=1;; --check) CHECK=1;; esac; done
PY="$KIT/.venv/bin/python"
if [ "$CHECK" = 1 ]; then [ -x "$PY" ] && exec "$PY" tools/doctor.py || exec python3 tools/doctor.py; fi

echo "== 1/6 System tools"
miss=""
for t in python3 ffmpeg node git; do command -v "$t" >/dev/null || miss="$miss $t"; done
if [ -n "$miss" ]; then
  echo "Missing:$miss"
  echo "  macOS:  brew install python@3.11 ffmpeg node git"
  echo "  Ubuntu: sudo apt install python3.11 python3.11-venv ffmpeg nodejs npm git"
  exit 1
fi

echo "== 2/6 Python venv + core packages"
[ -x "$PY" ] || python3 -m venv .venv
"$PY" -m pip install --upgrade pip -q
"$PY" -m pip install -r setup/requirements.txt -c setup/constraints.txt
[ "$TTS" = 1 ] && { "$PY" -m pip install -r setup/requirements-tts.txt -c setup/constraints.txt || echo "TTS packages failed (optional)"; }

echo "== 3/6 Models"
ARGS=""; [ "$TTS" = 1 ] && ARGS="$ARGS --tts"; [ "$ML" = 1 ] && ARGS="$ARGS --ml"
"$PY" setup/download_models.py $ARGS

echo "== 4/6 Claude Code skills"
"$PY" setup/install_skills.py

echo "== 5/6 Node tools"
command -v sculta-3d >/dev/null || npm i -g sculta-3d || echo "sculta-3d install failed (optional)"

echo "== 6/6 Optional heavy extras"
if [ "$ML" = 1 ]; then
  [ -x .venv-ml/bin/python ] || python3 -m venv .venv-ml
  .venv-ml/bin/python -m pip install --upgrade pip -q
  .venv-ml/bin/python -m pip install -r setup/requirements-ml.txt
fi
"$PY" tools/doctor.py
