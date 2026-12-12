"""Refresh the repo's  skills/  folder from the skills installed on THIS machine (maintainer tool).

    python setup/vendor_skills.py            # copy from $CLAUDE_CONFIG_DIR/skills (or ~/.claude/skills)
    python setup/vendor_skills.py --src DIR  # copy from another skills folder

Copies only the skills listed in skills/SKILLS.json. Drops nested .git folders (git would store them as empty
gitlinks), node_modules, __pycache__, and any file over 5 MB (showcase videos and GIFs), so the repo stays small.
The reverse direction (repo -> machine) is setup/install_skills.py.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEST = os.path.join(KIT, "skills")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "target", "dist", ".next"}
MAX_FILE = 5 * 2**20


def default_src() -> str:
    cfg = os.environ.get("CLAUDE_CONFIG_DIR")
    for c in ([os.path.join(cfg, "skills")] if cfg else []) + [os.path.expanduser("~/.claude-r/skills"),
                                                              os.path.expanduser("~/.claude/skills")]:
        if os.path.isdir(c):
            return c
    sys.exit("no skills folder found; pass --src")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=None)
    args = ap.parse_args()
    src_root = args.src or default_src()
    spec = json.load(open(os.path.join(DEST, "SKILLS.json"), encoding="utf-8"))
    names = list(spec["skills"])
    skipped_big, done, missing = [], [], []
    for n in names:
        src = os.path.join(src_root, n)
        if not os.path.isfile(os.path.join(src, "SKILL.md")):
            missing.append(n)
            continue
        dst = os.path.join(DEST, n)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        for dp, dns, fns in os.walk(src):
            dns[:] = [d for d in dns if d not in SKIP_DIRS]
            rel = os.path.relpath(dp, src)
            os.makedirs(os.path.join(dst, rel), exist_ok=True)
            for f in fns:
                p = os.path.join(dp, f)
                if os.path.getsize(p) > MAX_FILE:
                    skipped_big.append(os.path.relpath(p, src_root))
                    continue
                shutil.copy2(p, os.path.join(dst, rel, f))
        done.append(n)
    print(f"vendored {len(done)} skills from {src_root}")
    if missing:
        print("not installed here (kept as-is in repo):", ", ".join(missing))
    if skipped_big:
        print("skipped files > 5 MB:", *skipped_big, sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
