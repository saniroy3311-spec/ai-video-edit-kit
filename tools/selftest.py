"""Prove the kit works on this machine in ~1 minute, with no real footage.

    python tools/selftest.py            # needs the -TTS extras (Kokoro) for the speech checks

Builds two synthetic clips with the offline AI voice:
  1. one mic: a repeated phrase, "Sorry, let me say that again", a 2 s pause, a recording hole, a clipped burst
  2. two mics with bleed: HOST asks, GUEST answers
then runs Stage 1, the cut gate (one good and one mid-word cut) and the final QA gate, and checks each finding.
Everything goes to work/selftest/ (git-ignored).
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys

import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(KIT, "work", "selftest")
PY = sys.executable
results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, info: str = "") -> None:
    results.append((name, bool(ok), info))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}  {info}")


def ff(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def main() -> int:
    import soundfile as sf
    sys.path.insert(0, os.path.join(KIT, "tools"))
    try:
        from tts import kokoro
    except Exception as e:  # noqa: BLE001
        print(f"Kokoro TTS not available ({e}). Run setup with -TTS for the full selftest.")
        return 2
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    parts = ["Welcome to the show. Today we talk about mistakes.",
             "We were we were going to the park when it happened.",
             "Sorry, let me say that again.",
             "We were going to the park when it happened.",
             "Why do kids lie about small things?",
             "Because they are scared of the reaction, not the mistake."]
    print("making synthetic voice clips ...")
    tts = []
    for i, t in enumerate(parts):
        p = os.path.join(OUT, f"tts_{i}.wav")
        kokoro(t, p, "af_heart", 1.0, "en-us")
        x, sr = sf.read(p, dtype="float32")
        tts.append(x * 0.5)
    rng = np.random.default_rng(0)
    # clip 1: one mic
    chunks = []
    for i, x in enumerate(tts):
        chunks += [x, np.zeros(int(sr * (2.2 if i == 2 else 0.35)), np.float32)]
    starts = np.cumsum([0] + [len(c) for c in chunks])
    y = np.concatenate(chunks)
    y += rng.normal(0, 0.0015, len(y)).astype(np.float32)
    hole = starts[8] + int(0.6 * sr)
    y[hole:hole + int(0.18 * sr)] = 0
    clip = starts[10] + int(0.8 * sr)
    y[clip:clip + int(0.05 * sr)] = np.clip(y[clip:clip + int(0.05 * sr)] * 40, -1, 1)
    sf.write(os.path.join(OUT, "one.wav"), y, sr)
    dur = len(y) / sr
    ff("-f", "lavfi", "-i", f"color=c=0x334455:s=640x360:r=30:d={dur:.2f}", "-i", os.path.join(OUT, "one.wav"),
       "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", os.path.join(OUT, "one.mp4"))
    # clip 2: two mics with bleed
    plan = [("H", 0), ("G", 3), ("H", 4), ("G", 5)]
    h, g = [], []
    for who, i in plan:
        gap = np.zeros(int(0.5 * sr), np.float32)
        h += [tts[i] if who == "H" else tts[i] * 0.08, gap]
        g += [tts[i] if who == "G" else tts[i] * 0.08, gap]
    h, g = np.concatenate(h), np.concatenate(g)
    sf.write(os.path.join(OUT, "host.wav"), h + rng.normal(0, 0.001, len(h)).astype(np.float32), sr)
    sf.write(os.path.join(OUT, "guest.wav"), g + rng.normal(0, 0.001, len(g)).astype(np.float32), sr)
    ff("-f", "lavfi", "-i", f"color=c=0x223344:s=640x360:r=30:d={len(h) / sr:.2f}", "-i", os.path.join(OUT, "host.wav"),
       "-shortest", "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", os.path.join(OUT, "two.mp4"))

    U = os.path.join(KIT, "understand", "understand.py")
    print("Stage 1 on clip 1 ...")
    subprocess.run([PY, U, "--video", os.path.join(OUT, "one.mp4"), "--out", os.path.join(OUT, "a1")], check=True,
                   capture_output=True)
    iss = json.load(open(os.path.join(OUT, "a1", "issues.json"), encoding="utf-8"))
    types = {i["type"]: i for i in iss}
    check("transcript", os.path.getsize(os.path.join(OUT, "a1", "transcript.txt")) > 200)
    check("retake cue found", "retake_cue" in types)
    check("repeated phrase found", "repeat_false_start" in types)
    check("long pause found", "long_pause" in types)
    check("recording hole found", "dropout" in types and abs(types["dropout"]["t0"] - hole / sr) < 0.1,
          f"at {types.get('dropout', {}).get('t0')} (true {hole / sr:.2f})")
    check("clipping found", "clipping" in types and abs(types["clipping"]["t0"] - clip / sr) < 0.1,
          f"at {types.get('clipping', {}).get('t0')} (true {clip / sr:.2f})")
    q = json.load(open(os.path.join(OUT, "a1", "takes.json"), encoding="utf-8"))["questions"]
    check("question found", any("lie" in x["q"] for x in q))
    tx = open(os.path.join(OUT, "a1", "transcript.txt"), encoding="utf-8").read()
    check("no fake repeats in transcript", "happened. happened" not in tx and "mistakes. mistakes" not in tx)
    check("report.html written", os.path.isfile(os.path.join(OUT, "a1", "report.html")))

    print("Stage 1 on clip 2 (two mics) ...")
    subprocess.run([PY, U, "--video", os.path.join(OUT, "two.mp4"), "--mic", f"HOST={os.path.join(OUT, 'host.wav')}",
                    "--mic", f"GUEST={os.path.join(OUT, 'guest.wav')}", "--out", os.path.join(OUT, "a2"), "--skip", "face"],
                   check=True, capture_output=True)
    words = json.load(open(os.path.join(OUT, "a2", "words.json"), encoding="utf-8"))["words"]
    host_words = " ".join(w["w"] for w in words if w["speaker"] == "HOST").lower()
    guest_words = " ".join(w["w"] for w in words if w["speaker"] == "GUEST").lower()
    check("bleed removed / speakers right", "lie" in host_words and "lie" not in guest_words and "scared" in guest_words
          and "scared" not in host_words)
    q2 = json.load(open(os.path.join(OUT, "a2", "takes.json"), encoding="utf-8"))["questions"]
    check("question -> other speaker's answer", any(x["answer_speaker"] == "GUEST" for x in q2))

    print("cut gate ...")
    gw = [w for w in words if w["speaker"] == "GUEST"]
    a, b = gw[-2], gw[-1]
    mid = (a["t0"] + a["t1"]) / 2
    for name, out_t, expect in (("mid-word cut FAILS", mid, 1), ("cut in a pause PASSES", None, 0)):
        if out_t is None:
            hw = [w for w in words if w["speaker"] == "HOST"]
            # the 0.5 s gap after the host's first line ("... mistakes.") - inside the measured quiet run
            p = json.load(open(os.path.join(OUT, "a2", "pauses.json"), encoding="utf-8"))["all"]
            gap = next(x for x in p if x["after"].lower().startswith("mistakes") and x["q0"] is not None)
            out_t = (gap["q0"] + gap["q1"]) / 2
        edl = {"keep": [{"src_in": 0.0, "src_out": round(out_t, 3), "speaker": "HOST" if expect == 0 else "GUEST"},
                        {"src_in": round(len(h) / sr - 0.3, 3), "src_out": round(len(h) / sr, 3), "speaker": "GUEST"}]}
        p = os.path.join(OUT, f"edl_{expect}.json")
        json.dump(edl, open(p, "w"), indent=1)
        r = subprocess.run([PY, os.path.join(KIT, "tools", "cut_gate.py"), "--edl", p, "--analysis", os.path.join(OUT, "a2")],
                           capture_output=True, text=True)
        out_rows = json.load(open(os.path.join(OUT, "cut_gate.json")))["rows"]
        first = out_rows[0]["verdict"] if out_rows else "?"
        check(name, (first == "FAIL") == bool(expect), f"first edge {first}, {out_rows[0]['edge_db'] if out_rows else ''} dB")

    print("final QA gate ...")
    r = subprocess.run([PY, os.path.join(KIT, "tools", "qa_final.py"), os.path.join(OUT, "one.mp4")], capture_output=True)
    check("QA rejects an unmixed clip", r.returncode == 1)
    # the QA loudness reading must agree with an independent meter (pyloudnorm, ITU-R BS.1770)
    import pyloudnorm
    qa = json.load(open(os.path.join(OUT, "one.mp4.qa.json")))["checks"]["loudness"]["lufs"]
    ff("-i", os.path.join(OUT, "one.mp4"), "-vn", "-ac", "2", "-ar", "48000", os.path.join(OUT, "one_48k.wav"))
    x, r48 = sf.read(os.path.join(OUT, "one_48k.wav"))
    ref = pyloudnorm.Meter(r48).integrated_loudness(x)
    check("QA loudness matches an independent meter", qa is not None and abs(qa - ref) < 0.6,
          f"qa_final {qa} LUFS vs pyloudnorm {ref:.1f}")
    bad = [r for r in results if not r[1]]
    print(f"\nSELFTEST {'PASS' if not bad else 'FAIL'}: {len(results) - len(bad)}/{len(results)} checks")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
