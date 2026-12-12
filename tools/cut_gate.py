"""Cut-point gate: every cut edge must land on measured silence on the speaker's own mic (FAIL blocks delivery).

    python tools/cut_gate.py --project my_video                      # reads plan/edit_decisions.json
    python tools/cut_gate.py --edl edl.json --analysis projects/x/analysis

edit_decisions.json -> "keep": [{"src_in": 12.34, "src_out": 45.67, "speaker": "HOST"}, ...] in source seconds.
For each seam (piece A's out, piece B's in) it measures the loudest 10 ms inside +-20 ms of the edge on that
speaker's mic (envelope from Stage 1), relative to the mic's speech level. Louder than --limit (default -15 dB)
= the edge is inside a sound -> move it to a quiet dip or clear it by ear and list it in "gate_exceptions".
Also checks the word margins (>= 40 ms before a word starts, >= 60 ms after a word ends) against Stage 1 words.
ASR word times can be 0.3-0.6 s off: the envelope is the judge, the word check is a second opinion.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOP = 0.01


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project")
    ap.add_argument("--edl")
    ap.add_argument("--analysis")
    ap.add_argument("--limit", type=float, default=-15.0)
    a = ap.parse_args()
    if a.project:
        pdir = os.path.join(KIT, "projects", a.project)
        a.edl = a.edl or os.path.join(pdir, "plan", "edit_decisions.json")
        a.analysis = a.analysis or os.path.join(pdir, "analysis")
    edl = json.load(open(a.edl, encoding="utf-8"))
    keep = sorted(edl["keep"], key=lambda k: k.get("order", k["src_in"]))
    exc = {round(float(x), 2) for x in edl.get("gate_exceptions", [])}
    sound = json.load(open(os.path.join(a.analysis, "sound.json"), encoding="utf-8"))
    words = json.load(open(os.path.join(a.analysis, "words.json"), encoding="utf-8"))["words"]
    env = {k: np.load(os.path.join(a.analysis, "work", f"env_{k}.npy")) for k in sound["mics"]}
    default = next(iter(env))

    def edge_db(mic: str, t: float) -> float:
        e = env.get(mic, env[default])
        i0, i1 = max(0, int((t - 0.02) / HOP)), int((t + 0.02) / HOP) + 1
        return float(e[i0:i1].max() - sound["mics"].get(mic, sound["mics"][default])["speech_db"])

    def margin(mic: str, t: float, side: str) -> float | None:
        ws = [w for w in words if w["speaker"] in (mic, default) or len(env) == 1]
        if side == "out":  # time since the last word ended
            prev = [w["t1"] for w in ws if w["t0"] < t]
            return round(t - max(prev), 3) if prev else None
        nxt = [w["t0"] for w in ws if w["t1"] > t]
        return round(min(nxt) - t, 3) if nxt else None
    rows, fails = [], 0
    for k, (pa, pb) in enumerate(zip(keep, keep[1:])):
        if abs(pb["src_in"] - pa["src_out"]) < 0.03:
            continue  # contiguous: not a cut
        for side, t, mic in (("out", pa["src_out"], pa.get("speaker", default)),
                             ("in", pb["src_in"], pb.get("speaker", default))):
            db = edge_db(mic, t)
            m = margin(mic, t, side)
            m_bad = m is not None and 0 <= m < (0.06 if side == "out" else 0.04)
            bad = (db > a.limit or m_bad) and round(t, 2) not in exc
            fails += bad
            rows.append(dict(seam=k + 1, side=side, t=round(t, 3), mic=mic, edge_db=round(db, 1), word_margin=m,
                             verdict="FAIL" if bad else ("EXCEPTION" if round(t, 2) in exc else "ok")))
    out = os.path.join(os.path.dirname(a.edl), "cut_gate.json")
    json.dump(dict(limit_db=a.limit, rows=rows, fails=fails), open(out, "w", encoding="utf-8"), indent=1)
    for r in rows:
        if r["verdict"] != "ok":
            print(f"  seam {r['seam']:3d} {r['side']:3s} @ {r['t']:9.3f}  {r['mic']:6s} {r['edge_db']:+6.1f} dB  "
                  f"margin {r['word_margin']}  {r['verdict']}")
    print(f"CUT GATE {'PASS' if not fails else 'FAIL'}: {len(rows)} edges, {fails} fail (limit {a.limit} dB) -> {out}")
    return 0 if not fails else 1


if __name__ == "__main__":
    sys.exit(main())
