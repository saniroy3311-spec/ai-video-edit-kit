"""Start a new video project (any video, any brand).

    python tools/new_project.py my_video --video "D:/raw/clip.mov" --brand example --type talking_head
    python tools/new_project.py ep2 --video cam.mp4 --mic HOST=host.wav --mic GUEST=guest.wav --type podcast --brand acme
    python tools/new_project.py launch --video promo.mp4 --brand _template --lang hi --platforms youtube,shorts,reels

Creates projects/<name>/ with
    project.json   what this video is (type, brand, files, mics, language, platforms, style) - edit freely
    raw/           put (or link) the untouched source files here; never edited
    analysis/      Stage 1 output (understand.py)
    plan/          Stage 2-7 decisions: story_map.md, edit_decisions.json, screen_plan.json, creative_plan.md
    work/          temp renders, chunks, logs
    final/         delivered MP4s, SRTs, QA reports
Big source files are NOT copied unless --copy: project.json points at them (raw/ and final/ are git-ignored anyway).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TYPES = ["podcast", "talking_head", "interview", "shorts_only", "trailer", "explainer", "vox_collage", "product_promo",
         "vlog", "other"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name")
    ap.add_argument("--video", required=True, help="main video file (camera / screen)")
    ap.add_argument("--mic", action="append", default=[], help="NAME=path for a separate mic track (repeat)")
    ap.add_argument("--brand", default="_template", help="folder name under brands/")
    ap.add_argument("--type", default="talking_head", choices=TYPES)
    ap.add_argument("--lang", default="en")
    ap.add_argument("--platforms", default="youtube", help="comma list: youtube,shorts,reels,tiktok,linkedin")
    ap.add_argument("--style", default="", help="style name from references/STYLES.md (optional)")
    ap.add_argument("--copy", action="store_true", help="copy source files into raw/ instead of pointing at them")
    a = ap.parse_args()
    pdir = os.path.join(KIT, "projects", a.name)
    if os.path.exists(os.path.join(pdir, "project.json")):
        sys.exit(f"{pdir} already exists")
    if not os.path.isdir(os.path.join(KIT, "brands", a.brand)):
        sys.exit(f"brand '{a.brand}' not found in brands/ (copy brands/_template to brands/{a.brand} first)")
    for d in ("raw", "analysis", "plan", "work", "final"):
        os.makedirs(os.path.join(pdir, d), exist_ok=True)

    def place(path: str) -> str:
        path = os.path.abspath(path)
        if not os.path.isfile(path):
            sys.exit(f"not found: {path}")
        if a.copy:
            dst = os.path.join(pdir, "raw", os.path.basename(path))
            shutil.copy2(path, dst)
            return os.path.relpath(dst, pdir).replace("\\", "/")
        return path.replace("\\", "/")
    mics = {}
    for m in a.mic:
        k, _, v = m.partition("=")
        mics[k.strip().upper()] = place(v)
    pj = dict(name=a.name, type=a.type, brand=a.brand, video=place(a.video), mics=mics, language=a.lang,
              platforms=[p.strip() for p in a.platforms.split(",") if p.strip()], style=a.style,
              deliverables=dict(full=True, trailer=a.type in ("podcast", "interview"),
                                shorts=a.type in ("podcast", "interview", "talking_head", "shorts_only")),
              client_notes="", status="stage1_pending")
    with open(os.path.join(pdir, "project.json"), "w", encoding="utf-8") as f:
        json.dump(pj, f, indent=1)
    with open(os.path.join(pdir, "plan", "README.md"), "w", encoding="utf-8") as f:
        f.write("# Plan files (written in Stages 2-7, see docs/PROCESS.md)\n\n"
                "- story_map.md          topics, chapters, MUST-KEEP moments, question/answer pairs\n"
                "- edit_decisions.json   every keep / cut with reason + the user's OK\n"
                "- screen_plan.json      layout per moment (single / split / wide / card / b-roll)\n"
                "- creative_plan.md      intro, animation style, captions, music, trailer + shorts picks\n")
    print(f"created {pdir}\nnext:  python understand/understand.py --project {a.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
