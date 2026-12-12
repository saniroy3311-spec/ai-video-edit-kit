"""Final delivery gate for an MP4 (FAIL blocks delivery).

    python tools/qa_final.py final.mp4 [--lufs -14] [--tol 0.5] [--tp -1.0] [--allow-black 12.0-13.5,...]

Checks: streams present, integrated loudness (EBU R128) within target +- tol, true peak <= limit,
no unplanned black (blackdetect), no long digital silence, no frozen picture > 3 s. Writes <file>.qa.json.
Platform loudness: YouTube / Shorts / Reels / TikTok -14 LUFS, TP <= -1 dBTP (the kit default).
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys


def run(cmd: list[str]) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace").stderr


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--lufs", type=float, default=-14.0)
    ap.add_argument("--tol", type=float, default=0.5)
    ap.add_argument("--tp", type=float, default=-1.0)
    ap.add_argument("--allow-black", default="", help="planned black windows a-b,c-d (seconds)")
    a = ap.parse_args()
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
                                    a.file], capture_output=True, text=True, check=True).stdout)
    dur = float(pr["format"]["duration"])
    v = next((s for s in pr["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    res = dict(file=a.file, duration=round(dur, 2), checks={})
    res["checks"]["streams"] = dict(ok=bool(v and au), video=f"{v['width']}x{v['height']} {v['codec_name']}" if v else None,
                                    audio=au["codec_name"] if au else None)
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.file, "-map", "0:a:0", "-af", "ebur128=peak=true",
               "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", err)
    lra = re.findall(r"LRA:\s+([\d.]+) LU", err)
    lufs = float(i[-1]) if i else None
    peak = float(tp[-1]) if tp else None
    res["checks"]["loudness"] = dict(ok=lufs is not None and abs(lufs - a.lufs) <= a.tol, lufs=lufs, target=a.lufs,
                                     lra=float(lra[-1]) if lra else None)
    res["checks"]["true_peak"] = dict(ok=peak is not None and peak <= a.tp, dbtp=peak, limit=a.tp)
    allow = [tuple(map(float, w.split("-"))) for w in a.allow_black.split(",") if w]
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.file, "-map", "0:v:0", "-vf",
               "blackdetect=d=0.25:pic_th=0.97,freezedetect=n=0.003:d=3", "-an", "-f", "null", "-"])
    blacks = [(float(s), float(e)) for s, e in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", err)]
    stray = [b for b in blacks if not any(lo - 0.3 <= b[0] and b[1] <= hi + 0.3 for lo, hi in allow)]
    res["checks"]["black"] = dict(ok=not stray, stray=stray, planned=blacks and [b for b in blacks if b not in stray])
    fz = re.findall(r"freeze_start: ([\d.]+)", err)
    res["checks"]["freeze"] = dict(ok=not fz, starts=[float(x) for x in fz][:20])
    err = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.file, "-map", "0:a:0", "-af",
               "silencedetect=n=-60dB:d=2.5", "-f", "null", "-"])
    sil = re.findall(r"silence_start: ([\d.]+)", err)
    res["checks"]["silence"] = dict(ok=not sil, starts=[float(x) for x in sil][:20],
                                    note="> 2.5 s below -60 dB (fine if planned)")
    hard = ("streams", "loudness", "true_peak", "black")
    res["verdict"] = "PASS" if all(res["checks"][k]["ok"] for k in hard) else "FAIL"
    with open(a.file + ".qa.json", "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    for k, c in res["checks"].items():
        print(f"  [{'ok' if c['ok'] else '!!'}] {k}: {({x: y for x, y in c.items() if x != 'ok'})}")
    print(f"QA {res['verdict']}: {a.file}")
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
