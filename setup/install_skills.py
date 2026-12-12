"""Install the kit's Claude Code skills so every project can use them.

    python setup/install_skills.py              # install missing skills into $CLAUDE_CONFIG_DIR/skills (default ~/.claude/skills)
    python setup/install_skills.py --update     # also overwrite skills that are already installed
    python setup/install_skills.py --private    # + the owner-only skills from the private repo (needs access)
    python setup/install_skills.py --dest DIR   # install somewhere else (e.g. <project>/.claude/skills)
    python setup/install_skills.py --check      # list installed / missing only

Where each skill comes from (skills/SKILLS.json):
  - a copy in this repo's skills/<name>/  (always wins)
  - "git": cloned from its upstream repo (sparse + shallow, one clone per repo) - always the author's own version
  - "private": only with --private
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(KIT, "skills")
IGNORE = shutil.ignore_patterns(".git", "node_modules", "target", "__pycache__")


def git(*args: str, cwd: str | None = None) -> bool:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if r.returncode:
        print(f"    git {' '.join(args[:2])}: {r.stderr.strip()[:200]}")
    return r.returncode == 0


def sparse_clone(repo: str, subdirs: list[str], tmp: str) -> str | None:
    """Shallow, blob-filtered, sparse clone holding only the needed folders. Returns the checkout dir."""
    dst = os.path.join(tmp, str(abs(hash(repo))))
    if os.path.isdir(dst):
        return dst
    whole = any(not s for s in subdirs)
    args = ["clone", "--depth", "1", "--quiet"] + ([] if whole else ["--filter=blob:none", "--sparse"]) + [repo, dst]
    if not git(*args):
        return None
    if not whole and not git("sparse-checkout", "set", "--no-cone", *[s.strip("/") + "/" for s in subdirs], cwd=dst):
        return None
    return dst


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--private", action="store_true")
    ap.add_argument("--dest")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    cfg = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")
    dest = a.dest or os.path.join(cfg, "skills")
    spec = json.load(open(os.path.join(SRC, "SKILLS.json"), encoding="utf-8"))
    skills: dict[str, dict] = spec["skills"]
    have_local = {n for n in skills if os.path.isfile(os.path.join(SRC, n, "SKILL.md"))}
    wanted = [n for n, s in skills.items() if n in have_local or s["src"] != "private" or a.private]
    if a.check:
        miss = [n for n in wanted if not os.path.isfile(os.path.join(dest, n, "SKILL.md"))]
        print(f"{dest}: {len(wanted) - len(miss)}/{len(wanted)} kit skills installed"
              + (f"; missing: {', '.join(miss)}" if miss else ""))
        return 1 if miss else 0
    os.makedirs(dest, exist_ok=True)
    todo = [n for n in wanted if a.update or not os.path.isfile(os.path.join(dest, n, "SKILL.md"))]
    done, failed = [], []
    tmp = tempfile.mkdtemp(prefix="kit_skills_")
    try:
        private_root = None
        by_repo: dict[str, list[str]] = {}
        for n in todo:
            s = skills[n]
            if n not in have_local and s["src"] == "git":
                by_repo.setdefault(s["repo"], []).append(s.get("subdir", ""))
        clones = {}
        for repo, subs in by_repo.items():
            print(f"  cloning {repo} ...")
            clones[repo] = sparse_clone(repo, subs, tmp)
        if a.private:
            print("  cloning the private repo ...")
            private_root = sparse_clone(spec.get("private_repo", ""), ["skills"], tmp)
            if not private_root:
                print("  ! private repo not reachable (log in with `gh auth login` as the owner)")
            else:  # every skill in the private repo, listed here or not
                for d in sorted(os.listdir(os.path.join(private_root, "skills"))):
                    if os.path.isfile(os.path.join(private_root, "skills", d, "SKILL.md")) and d not in skills:
                        skills[d] = {"src": "private"}
                        wanted.append(d)
                        if a.update or not os.path.isfile(os.path.join(dest, d, "SKILL.md")):
                            todo.append(d)
        for n in todo:
            s = skills[n]
            if n in have_local:
                src = os.path.join(SRC, n)
            elif s["src"] == "git":
                root = clones.get(s["repo"])
                src = os.path.join(root, s.get("subdir", "")) if root else None
            else:
                src = os.path.join(private_root, "skills", n) if private_root else None
            if not src or not os.path.isfile(os.path.join(src, "SKILL.md")):
                failed.append(n)
                continue
            dst = os.path.join(dest, n)
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=IGNORE)
            done.append(n)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"installed {len(done)} skills into {dest}; {len(wanted) - len(todo)} already there (use --update to overwrite)")
    if failed:
        print("  not installed:", ", ".join(failed))
    skipped = [n for n, s in skills.items() if s["src"] == "private" and n not in wanted]
    if skipped:
        print(f"  {len(skipped)} owner-only skills skipped (add --private if you have access)")
    for s in skills.values():
        if s.get("cli"):
            print(f"  CLI for a skill: {s['cli']}")
    names = [f"{n} -> {s['load_as']}" for n, s in skills.items() if s.get("load_as")]
    print("  some skills load under another name:", ", ".join(names))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
