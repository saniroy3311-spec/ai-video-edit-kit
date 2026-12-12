"""STAGE 1 - understand a raw video before any edit decision.

Turns the raw video into text + data, then lists every problem it can measure. It never cuts anything: the output is
read by the editor (Claude) in Stage 2 (see docs/PROCESS.md), who decides what to keep and cut, and the user approves.

    python understand/understand.py --project my_video                 # uses projects/my_video/project.json
    python understand/understand.py --video raw.mp4 --out out_dir      # one file, its own audio
    python understand/understand.py --video cam.mp4 --mic HOST=host.wav --mic GUEST=guest.wav --out out_dir
    python understand/understand.py --video raw.mov --lang hi --out out_dir   # non-English: multilingual model

Steps (each one is resumable: its output file is reused unless --force):
  probe        probe.json            streams, duration, fps, size, rotation
  audio        work/<mic>.wav        16 kHz mono per mic + 10 ms loudness envelope (env_<mic>.npy)
  asr          words.json            faster-whisper, word times, un-prompted (no hallucinated repeats), per mic;
                                     mic bleed (the other person heard faintly) is dropped by level
  sound        sound.json            speech level, noise floor, dropouts, clipping, bumps/pops, overlap talk
  pauses       pauses.json           every gap, measured on the audio (not only ASR times), per-speaker rhythm,
                                     a suggested length for each long pause
  takes        takes.json            fillers, stutters, repeated phrases / false starts, retake cues, unclear words,
                                     dead air, questions (a question must keep its answer)
  face         face.json             2 fps scan: faces, look-away, eyes closed, yawn, blur, dark, big movement,
                                     shot changes, contact sheet
  report       issues.json, transcript.txt, report.html (open it in a browser)

RAM: runs one model at a time (Whisper small int8 ~0.7 GB, face model ~0.1 GB), 2 threads. Run long videos through
tools/safe.ps1 on an 8 GB machine.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time

import numpy as np

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(KIT, "models")
HOP = 0.01  # envelope hop, seconds
FILLERS = {"um", "uh", "er", "erm", "ah", "uhm", "umm", "hmm", "mm", "mhm", "uhh", "ehm"}
RETAKE = re.compile(
    r"\b(let me (start|say|try|do) (that |this |it )?(again|over)|start (over|again)|one more time|"
    r"sorry,? (let me|i mean|again)|can (we|i) (redo|do (that|this|it) again)|take two|cut (that|this)|"
    r"hold on|wait,? wait|scratch that|i'll say (that|it) again|from the top)\b", re.I)


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def tc(t: float) -> str:
    m, s = divmod(max(0.0, t), 60)
    return f"{int(m):02d}:{s:04.1f}"


def save(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def runs(mask: np.ndarray, min_len: int = 1) -> list[tuple[int, int]]:
    """[start, end) index runs where mask is True, at least min_len long."""
    m = np.concatenate([[False], mask.astype(bool), [False]])
    d = np.diff(m.astype(np.int8))
    s, e = np.where(d == 1)[0], np.where(d == -1)[0]
    return [(int(a), int(b)) for a, b in zip(s, e) if b - a >= min_len]


def merge_spans(items: list[dict], gap: float) -> list[dict]:
    items = sorted(items, key=lambda x: x["t0"])
    out: list[dict] = []
    for it in items:
        if out and it["t0"] - out[-1]["t1"] <= gap and it.get("type") == out[-1].get("type") \
                and it.get("speaker") == out[-1].get("speaker"):
            out[-1]["t1"] = max(out[-1]["t1"], it["t1"])
            out[-1]["n"] = out[-1].get("n", 1) + 1
        else:
            out.append(dict(it))
    return out


# ----------------------------------------------------------------------------------------------------------- probe
def ffprobe(path: str) -> dict:
    r = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def step_probe(ctx) -> dict:
    out = os.path.join(ctx.out, "probe.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)
    j = ffprobe(ctx.video)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = [s for s in j["streams"] if s["codec_type"] == "audio"]
    rot = 0
    if v:
        rot = int(float(v.get("tags", {}).get("rotate", 0) or 0))
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd:
                rot = int(float(sd["rotation"]))
    w, h = (int(v["width"]), int(v["height"])) if v else (0, 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    fps = 0.0
    if v and v.get("avg_frame_rate", "0/0") != "0/0":
        n, d = v["avg_frame_rate"].split("/")
        fps = float(n) / float(d) if float(d) else 0.0
    info = dict(file=ctx.video, duration=float(j["format"].get("duration", 0)), width=w, height=h, fps=round(fps, 3),
                rotation=rot, video_codec=v.get("codec_name") if v else None,
                audio_streams=[dict(index=s["index"], codec=s.get("codec_name"), channels=s.get("channels"),
                                    rate=s.get("sample_rate")) for s in a],
                size_mb=round(int(j["format"].get("size", 0)) / 1e6, 1))
    save(out, info)
    log(f"probe: {tc(info['duration'])}  {w}x{h} @ {info['fps']} fps, {len(a)} audio stream(s)")
    return info


# ----------------------------------------------------------------------------------------------------------- audio
def parse_mics(ctx) -> dict[str, tuple[str, str | None]]:
    """NAME -> (path, ffmpeg audio map or None)."""
    mics = {}
    for spec in ctx.mics or []:
        name, _, path = spec.partition("=")
        stream = None
        if "#" in path:
            path, stream = path.rsplit("#", 1)
        mics[name.strip().upper()] = (path.strip().strip('"'), stream)
    if not mics:
        mics["MAIN"] = (ctx.video, None)
    return mics


def envelope(wav: str) -> np.ndarray:
    import soundfile as sf
    out = []
    with sf.SoundFile(wav) as f:
        n = int(f.samplerate * HOP)
        while True:
            x = f.read(n * 6000, dtype="float32")
            if len(x) == 0:
                break
            if x.ndim > 1:
                x = x.mean(1)
            m = len(x) // n
            if m:
                out.append(20 * np.log10(np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) + 1e-7))
    return np.concatenate(out).astype(np.float32) if out else np.zeros(0, np.float32)


def step_audio(ctx) -> dict:
    mics = parse_mics(ctx)
    res = {}
    for name, (path, stream) in mics.items():
        wav = os.path.join(ctx.work, f"{name}.wav")
        env = os.path.join(ctx.work, f"env_{name}.npy")
        if not (os.path.isfile(wav) and os.path.isfile(env)) or ctx.force:
            cmd = ["ffmpeg", "-v", "error", "-y", "-threads", str(ctx.threads), "-i", path]
            if stream is not None:
                cmd += ["-map", f"0:a:{stream}"]
            cmd += ["-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav]
            log(f"audio: extracting {name} <- {os.path.basename(path)}")
            subprocess.run(cmd, check=True)
            np.save(env, envelope(wav))
        res[name] = dict(wav=wav, env=env, source=path)
    return res


# ------------------------------------------------------------------------------------------------------------- asr
def whisper_model_path(name: str) -> str:
    local = os.path.join(MODELS, "whisper", name)
    return local if os.path.isfile(os.path.join(local, "model.bin")) else name


def step_asr(ctx, audio: dict) -> list[dict]:
    out = os.path.join(ctx.out, "words.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)["words"]
    from faster_whisper import WhisperModel
    model_name = ctx.model or ("small.en" if ctx.lang in (None, "en") else "small")
    path = whisper_model_path(model_name)
    log(f"asr: loading Whisper '{model_name}' ({'local models/' if os.path.isdir(path) else 'download'})")
    model = WhisperModel(path, device="cpu", compute_type="int8", cpu_threads=ctx.threads)
    words, segs = [], []
    for name, a in audio.items():
        t_start = time.time()
        it, info = model.transcribe(a["wav"], language=None if ctx.lang == "auto" else (ctx.lang or "en"),
                                    beam_size=ctx.beam, word_timestamps=True, vad_filter=True,
                                    vad_parameters=dict(min_silence_duration_ms=250),
                                    condition_on_previous_text=False)
        last = 0
        for s in it:
            segs.append(dict(speaker=name, t0=round(s.start, 3), t1=round(s.end, 3), text=s.text.strip()))
            for w in s.words or []:
                words.append(dict(speaker=name, t0=round(w.start, 3), t1=round(w.end, 3), w=w.word.strip(),
                                  p=round(w.probability, 3)))
            if s.end - last > 120:
                last = s.end
                el = time.time() - t_start
                log(f"asr {name}: {tc(s.end)} done ({s.end / max(el, 1):.1f}x real time)")
        log(f"asr {name}: {sum(1 for w in words if w['speaker'] == name)} words, language {info.language}")
    del model
    words = drop_bleed(words, audio) if len(audio) > 1 else words
    words.sort(key=lambda w: (w["t0"], w["speaker"]))
    save(out, dict(model=model_name, lang=ctx.lang, beam=ctx.beam, segments=segs, words=words))
    return words


def drop_bleed(words: list[dict], audio: dict) -> list[dict]:
    """A word transcribed on mic A that is much louder on mic B is B's voice bleeding into A: drop it."""
    env = {k: np.load(v["env"]) for k, v in audio.items()}
    lvl = {}
    for k, e in env.items():
        idx = [i for w in words if w["speaker"] == k for i in range(int(w["t0"] / HOP), int(w["t1"] / HOP))]
        idx = [i for i in idx if i < len(e)]
        lvl[k] = float(np.percentile(e[idx], 80)) if idx else float(np.percentile(e, 90))
    kept, dropped = [], 0
    for w in words:
        a, b = int(w["t0"] / HOP), max(int(w["t1"] / HOP), int(w["t0"] / HOP) + 1)
        rel = {k: float(e[a:b].mean()) - lvl[k] if b <= len(e) else -99 for k, e in env.items()}
        own = rel[w["speaker"]]
        if any(v > own + 6 for k, v in rel.items() if k != w["speaker"]):
            dropped += 1
            continue
        kept.append(w)
    log(f"asr: dropped {dropped} bleed words (other mic louder by > 6 dB)")
    return kept


# ----------------------------------------------------------------------------------------------------------- sound
def step_sound(ctx, audio: dict, words: list[dict]) -> dict:
    out = os.path.join(ctx.out, "sound.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)
    import soundfile as sf
    res = {"mics": {}, "issues": []}
    for name, a in audio.items():
        e = np.load(a["env"])
        n = len(e)
        speech = np.zeros(n, bool)
        for w in words:
            if w["speaker"] == name:
                speech[int(w["t0"] / HOP):int(w["t1"] / HOP) + 1] = True
        speech = speech[:n]
        sp_lvl = float(np.percentile(e[speech], 80)) if speech.any() else float(np.percentile(e, 90))
        quiet = e[~speech] if (~speech).any() else e
        floor = float(np.percentile(quiet, 10))
        info = dict(speech_db=round(sp_lvl, 1), noise_floor_db=round(floor, 1), snr_db=round(sp_lvl - floor, 1))
        if floor > -50:
            res["issues"].append(dict(type="noisy_recording", cat="sound", sev="medium", speaker=name, t0=0, t1=n * HOP,
                                      evidence=f"noise floor {floor:.0f} dBFS (want < -55)",
                                      suggest="denoise: ffmpeg arnndn=m=models/denoise/cb.rnnn or noisereduce"))
        # dropouts: near-digital silence in the middle of speech (a recording hole sounds like a muted word)
        talky = e > sp_lvl - 20
        cs = np.concatenate([[0], np.cumsum(talky)])
        for s, t in runs(e < -72, int(0.06 / HOP)):
            lo, hi = max(0, s - 150), min(n, t + 150)
            if cs[s] - cs[lo] > 5 and cs[hi] - cs[t] > 5:
                res["issues"].append(dict(type="dropout", cat="sound", sev="high", speaker=name, t0=s * HOP, t1=t * HOP,
                                          evidence=f"{(t - s) * HOP * 1000:.0f} ms hole below -72 dBFS inside speech",
                                          suggest="cut the hole, not the word next to it; or patch from another take"))
        # bumps / pops: a short burst far above the local level
        p = 10 ** (e / 10)
        k = int(1.0 / HOP)
        c = np.concatenate([[0], np.cumsum(p)])
        idx = np.arange(n)
        loc = (c[np.minimum(n, idx + k // 2)] - c[np.maximum(0, idx - k // 2)]) / k
        burst = (p > loc * 25) & (e > sp_lvl + 4)
        for s, t in runs(burst):
            if (t - s) * HOP <= 0.15:
                res["issues"].append(dict(type="bump_pop", cat="sound", sev="medium", speaker=name, t0=s * HOP,
                                          t1=t * HOP, evidence=f"burst {e[s:t].max() - sp_lvl:+.0f} dB over speech",
                                          suggest="listen: mic bump / plosive / click; de-click or duck 30 ms"))
        # clipping (on the 16 kHz copy: approximate, flags runs of >= 3 samples at full scale)
        clip_t = []
        with sf.SoundFile(a["wav"]) as f:
            sr, pos = f.samplerate, 0
            while True:
                x = f.read(sr * 30, dtype="float32")
                if len(x) == 0:
                    break
                hot = np.abs(x) >= 0.985
                if hot.sum() >= 3:
                    for s, t in runs(hot, 3):
                        clip_t.append((pos + s) / sr)
                pos += len(x)
        for t in clip_t:
            res["issues"].append(dict(type="clipping", cat="sound", sev="high", speaker=name, t0=t, t1=t + 0.05,
                                      evidence="samples at full scale", suggest="listen; declip or use the other mic"))
        res["mics"][name] = info
        log(f"sound {name}: speech {sp_lvl:.0f} dBFS, floor {floor:.0f}, SNR {sp_lvl - floor:.0f} dB")
    # overlap talk: two speakers' words overlapping for > 0.6 s
    if len(audio) > 1:
        by = sorted(words, key=lambda w: w["t0"])
        for i, w in enumerate(by):
            for v in by[i + 1:i + 12]:
                if v["speaker"] != w["speaker"] and v["t0"] < w["t1"]:
                    ov = min(w["t1"], v["t1"]) - v["t0"]
                    if ov > 0.25:
                        res["issues"].append(dict(type="overlap_talk", cat="sound", sev="low",
                                                  speaker=f"{w['speaker']}+{v['speaker']}", t0=v["t0"],
                                                  t1=min(w["t1"], v["t1"]), evidence=f"'{w['w']}' / '{v['w']}'",
                                                  suggest="cutting here clips one of them; prefer a cut elsewhere"))
    res["issues"] = merge_spans(res["issues"], 0.4)
    save(out, res)
    return res


# ---------------------------------------------------------------------------------------------------------- pauses
def step_pauses(ctx, audio: dict, words: list[dict], sound: dict) -> dict:
    out = os.path.join(ctx.out, "pauses.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)
    env = {k: np.load(v["env"]) for k, v in audio.items()}
    lvl = {k: sound["mics"][k]["speech_db"] for k in env}
    n = min(len(e) for e in env.values())
    # "anyone talking" on the audio itself (ASR times can be 0.3-0.6 s off)
    loud = np.zeros(n, bool)
    for k, e in env.items():
        loud |= e[:n] > lvl[k] - 25
    gaps, within, turn = [], {}, []
    for a, b in zip(words, words[1:]):
        g = b["t0"] - a["t1"]
        if g <= 0.05:
            continue
        # acoustic pause: the quiet run around the gap midpoint
        mid = int((a["t1"] + b["t0"]) / 2 / HOP)
        if 0 <= mid < n and not loud[mid]:
            lo = mid
            while lo > 0 and not loud[lo - 1]:
                lo -= 1
            hi = mid
            while hi < n - 1 and not loud[hi + 1]:
                hi += 1
            ac0, ac1 = lo * HOP, (hi + 1) * HOP
        else:
            ac0 = ac1 = None
        same = a["speaker"] == b["speaker"]
        rec = dict(t0=round(a["t1"], 3), t1=round(b["t0"], 3), asr_gap=round(g, 3),
                   quiet=round(ac1 - ac0, 3) if ac0 is not None else 0.0,
                   q0=round(ac0, 3) if ac0 is not None else None, q1=round(ac1, 3) if ac1 is not None else None,
                   speaker=a["speaker"] if same else f"{a['speaker']}>{b['speaker']}", kind="within" if same else "turn",
                   after=a["w"], before=b["w"], after_question=a["w"].endswith("?"))
        gaps.append(rec)
        (within.setdefault(a["speaker"], []) if same else turn).append(rec["quiet"] or g)
    def st(v):
        if not v:
            return None
        v = np.array(v)
        return dict(n=len(v), median=round(float(np.median(v)), 3), p75=round(float(np.percentile(v, 75)), 3),
                    p90=round(float(np.percentile(v, 90)), 3))
    stats = {"within": {k: st(v) for k, v in within.items()}, "turn": st(turn)}
    long_ = []
    for g in gaps:
        length = g["quiet"] or g["asr_gap"]
        if length < ctx.long_pause:
            continue
        if g["kind"] == "within":
            s = stats["within"].get(g["speaker"]) or {"p75": 0.45}
            target = float(np.clip(s["p75"], 0.30, 0.60))
        else:
            target = float(np.clip((stats["turn"] or {"p75": 0.5})["p75"], 0.35, 0.80))
        if g["after_question"]:
            target = max(target, 0.5)  # the listener needs a beat to hear the question land
        long_.append(dict(g, length=round(length, 3), suggest_keep=round(target, 2),
                          note="question -> answer: shorten, never remove" if g["after_question"] else ""))
    res = dict(rules=dict(long_pause=ctx.long_pause, min_keep=0.25,
                          how="shorten long pauses to suggest_keep (the speaker's own p75 rhythm, 0.30-0.60 s within a "
                              "speaker, 0.35-0.80 s at a turn). Keep a longer beat before an important line and after a "
                              "joke or emotional line. Cut edges inside the quiet run [q0, q1] only."),
               stats=stats, long=long_, all=gaps)
    save(out, res)
    log(f"pauses: {len(gaps)} gaps, {len(long_)} long (>= {ctx.long_pause} s)")
    return res


# ----------------------------------------------------------------------------------------------------------- takes
def norm(w: str) -> str:
    return re.sub(r"[^\w']+", "", w.lower())


def step_takes(ctx, words: list[dict], segs: list[dict]) -> dict:
    out = os.path.join(ctx.out, "takes.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)
    issues = []
    by_spk: dict[str, list[dict]] = {}
    for w in words:
        by_spk.setdefault(w["speaker"], []).append(w)
    for spk, ws in by_spk.items():
        nw = [norm(w["w"]) for w in ws]
        for i, w in enumerate(ws):
            if nw[i] in FILLERS:
                issues.append(dict(type="filler", cat="take", sev="low", speaker=spk, t0=w["t0"], t1=w["t1"],
                                   evidence=w["w"], suggest="cut only if the edges land on silence; keep if it carries "
                                                            "a thinking beat the viewer needs"))
        # immediate repeats of 1-5 word phrases ("I I", "we were we were going")
        i = 0
        while i < len(ws):
            hit = 0
            for n in (5, 4, 3, 2, 1):
                if i + 2 * n <= len(ws) and nw[i:i + n] == nw[i + n:i + 2 * n] and all(nw[i:i + n]) \
                        and ws[i + n]["t0"] - ws[i + n - 1]["t1"] < 1.5 and not (n == 1 and nw[i] in FILLERS):
                    hit = n
                    break
            if hit:
                phrase = " ".join(w["w"] for w in ws[i:i + hit])
                issues.append(dict(type="stutter" if hit == 1 else "repeat_false_start", cat="take",
                                   sev="low" if hit == 1 else "medium", speaker=spk, t0=ws[i]["t0"],
                                   t1=ws[i + hit - 1]["t1"], evidence=f"'{phrase}' said twice",
                                   suggest="cut the FIRST copy (t0..t1) if the seam is silent; check by ear"))
                i += hit
            else:
                i += 1
        # unclear speech: >= 3 low-confidence words in a row
        low = np.array([w["p"] < 0.45 for w in ws])
        for s, t in runs(low, 3):
            issues.append(dict(type="unclear_speech", cat="take", sev="low", speaker=spk, t0=ws[s]["t0"],
                               t1=ws[t - 1]["t1"], evidence=" ".join(w["w"] for w in ws[s:t]),
                               suggest="listen: mumble, crosstalk, noise, or a mis-heard name"))
    # retake cues ("let me say that again") -> the take before it is probably bad
    for s in segs:
        m = RETAKE.search(s["text"])
        if m:
            issues.append(dict(type="retake_cue", cat="take", sev="high", speaker=s["speaker"], t0=s["t0"], t1=s["t1"],
                               evidence=s["text"][:160],
                               suggest="find the bad take before this cue and the good take after it; keep one"))
    # dead air: nobody speaks for a long time
    ws = sorted(words, key=lambda w: w["t0"])
    for a, b in zip(ws, ws[1:]):
        if b["t0"] - a["t1"] >= ctx.dead_air:
            issues.append(dict(type="dead_air", cat="take", sev="medium", speaker="ALL", t0=a["t1"], t1=b["t0"],
                               evidence=f"{b['t0'] - a['t1']:.1f} s with no words",
                               suggest="check the picture: setup / technical break -> cut; reaction -> keep a beat"))
    # questions: a cut that starts right after a question fails unless the answer is kept
    # (from the words, not the segments: one ASR segment often holds the question AND the start of the answer)
    questions = []
    multi = len({w["speaker"] for w in ws}) > 1
    start = 0
    for i, w in enumerate(ws):
        if i > 0 and (ws[i - 1]["w"][-1:] in ".?!" or ws[i - 1]["speaker"] != w["speaker"]
                      or w["t0"] - ws[i - 1]["t1"] > 1.5):
            start = i
        if w["w"].endswith("?"):
            ans = next((x for x in ws[i + 1:i + 80] if x["speaker"] != w["speaker"] or not multi), None)
            questions.append(dict(t0=ws[start]["t0"], t1=w["t1"], speaker=w["speaker"],
                                  q=" ".join(x["w"] for x in ws[start:i + 1]),
                                  answer_t0=ans["t0"] if ans else None, answer_speaker=ans["speaker"] if ans else None))
    res = dict(issues=merge_spans(issues, 0.3), questions=questions)
    save(out, res)
    log(f"takes: {len(res['issues'])} items, {len(questions)} questions")
    return res


# ------------------------------------------------------------------------------------------------------------ face
def face_engine():
    """MediaPipe FaceLandmarker (blendshapes) if available, else OpenCV YuNet (boxes only)."""
    task = os.path.join(MODELS, "face", "face_landmarker.task")
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import BaseOptions, vision
        if os.path.isfile(task):
            opts = vision.FaceLandmarkerOptions(base_options=BaseOptions(model_asset_path=task),
                                                running_mode=vision.RunningMode.VIDEO, num_faces=4,
                                                output_face_blendshapes=True)
            lm = vision.FaceLandmarker.create_from_options(opts)

            def detect(rgb, ts_ms):
                r = lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts_ms)
                faces = []
                for k, pts in enumerate(r.face_landmarks):
                    xs = np.array([p.x for p in pts])
                    ys = np.array([p.y for p in pts])
                    bs = {c.category_name: c.score for c in r.face_blendshapes[k]} if r.face_blendshapes else {}
                    nose, le, re_ = pts[1], pts[33], pts[263]
                    eye_d = max(abs(re_.x - le.x), 1e-3)
                    yaw = (nose.x - (le.x + re_.x) / 2) / eye_d
                    faces.append(dict(box=[float(xs.min()), float(ys.min()), float(xs.max()), float(ys.max())],
                                      yaw=round(float(yaw), 3),
                                      blink=round(min(bs.get("eyeBlinkLeft", 0), bs.get("eyeBlinkRight", 0)), 3),
                                      jaw=round(bs.get("jawOpen", 0), 3)))
                return faces
            return "mediapipe", detect, lm.close
    except Exception as e:  # noqa: BLE001
        log(f"face: mediapipe unavailable ({e}); falling back to YuNet")
    import cv2
    onnx = os.path.join(MODELS, "face", "face_detection_yunet_2023mar.onnx")
    if not os.path.isfile(onnx):
        return None, None, None
    det = {"m": None}

    def detect(rgb, ts_ms):
        h, w = rgb.shape[:2]
        if det["m"] is None:
            det["m"] = cv2.FaceDetectorYN.create(onnx, "", (w, h), 0.7)
        _, f = det["m"].detect(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
        out = []
        for r in (f if f is not None else []):
            x, y, bw, bh = r[:4]
            ex = (r[4] + r[6]) / 2
            yaw = (r[8] - ex) / max(abs(r[6] - r[4]), 1)
            out.append(dict(box=[x / w, y / h, (x + bw) / w, (y + bh) / h], yaw=round(float(yaw), 3), blink=None,
                            jaw=None))
        return out
    return "yunet", detect, lambda: None


def step_face(ctx, probe: dict, words: list[dict]) -> dict:
    out = os.path.join(ctx.out, "face.json")
    if os.path.isfile(out) and not ctx.force:
        return load(out)
    import cv2
    if not probe["width"]:
        return dict(engine=None, samples=[], issues=[], shots=[])
    engine, detect, close = face_engine()
    W = 480
    H = int(round(W * probe["height"] / probe["width"] / 2) * 2)
    fps = ctx.face_fps
    cmd = ["ffmpeg", "-v", "error", "-threads", str(ctx.threads), "-i", ctx.video, "-an", "-vf",
           f"fps={fps},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 3 * 4)
    samples, thumbs = [], []
    step_thumb = max(5.0, probe["duration"] / 48)
    prev_gray, prev_hist, k, next_thumb = None, None, 0, 0.0
    log(f"face: scanning at {fps} fps with {engine or 'no face model'}")
    while True:
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        rgb = np.frombuffer(buf, np.uint8).reshape(H, W, 3)
        t = k / fps
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [32, 32], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        motion = float(np.abs(gray.astype(np.int16) - prev_gray).mean()) if prev_gray is not None else 0.0
        shot = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)) if prev_hist is not None else 1.0
        faces = detect(np.ascontiguousarray(rgb), int(t * 1000)) if detect else []
        for f in faces:
            x0, y0, x1, y1 = [int(round(v)) for v in (f["box"][0] * W, f["box"][1] * H, f["box"][2] * W, f["box"][3] * H)]
            crop = gray[max(0, y0):max(y0 + 1, y1), max(0, x0):max(x0 + 1, x1)]
            f["sharp"] = round(float(cv2.Laplacian(crop, cv2.CV_64F).var()), 1) if crop.size > 64 else None
            f["box"] = [round(v, 3) for v in f["box"]]
        samples.append(dict(t=round(t, 2), luma=round(float(gray.mean()), 1), motion=round(motion, 2),
                            shot=round(shot, 3), faces=faces))
        if t >= next_thumb:
            th = cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), (240, int(240 * H / W)))
            cv2.putText(th, tc(t), (6, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 2, cv2.LINE_AA)
            thumbs.append(th)
            next_thumb += step_thumb
        prev_gray, prev_hist, k = gray.astype(np.int16), hist, k + 1
        if k % int(fps * 300) == 0:
            log(f"face: {tc(t)}")
    proc.wait()
    close()
    if thumbs:
        cols = 6
        rows = (len(thumbs) + cols - 1) // cols
        blank = np.zeros_like(thumbs[0])
        grid = [np.hstack((thumbs + [blank] * (rows * cols - len(thumbs)))[r * cols:(r + 1) * cols]) for r in range(rows)]
        cv2.imwrite(os.path.join(ctx.out, "contact_sheet.jpg"), np.vstack(grid), [cv2.IMWRITE_JPEG_QUALITY, 82])
    res = dict(engine=engine, fps=fps, samples=samples)
    res.update(face_issues(samples, fps, words))
    save(out, res)
    log(f"face: {len(samples)} samples, {len(res['issues'])} issues, {len(res['shots'])} shot changes")
    return res


def face_issues(samples: list[dict], fps: float, words: list[dict]) -> dict:
    n = len(samples)
    if not n:
        return dict(issues=[], shots=[])
    dt = 1 / fps
    talking = np.zeros(n, bool)
    for w in words:
        talking[int(w["t0"] * fps):int(w["t1"] * fps) + 1] = True
    talking = talking[:n]
    nf = np.array([len(s["faces"]) for s in samples])
    main = [max(s["faces"], key=lambda f: (f["box"][2] - f["box"][0]) * (f["box"][3] - f["box"][1]))
            if s["faces"] else None for s in samples]
    issues = []

    def add(mask, typ, sev, min_s, ev, sug):
        for a, b in runs(np.asarray(mask), max(1, int(round(min_s * fps)))):
            issues.append(dict(type=typ, cat="face", sev=sev, speaker="", t0=round(a * dt, 2), t1=round(b * dt, 2),
                               evidence=ev, suggest=sug))
    if np.median(nf) >= 1:
        add(nf == 0, "no_face", "medium", 2.0, "no face in frame", "the speaker left frame / turned away: cut or cover")
    edge = np.array([bool(f) and (f["box"][0] < 0.005 or f["box"][2] > 0.995 or f["box"][1] < 0.0) for f in main])
    add(edge, "face_cut_off", "low", 1.0, "face touches the frame edge", "reframe (crop/shift) or choose another angle")
    yaw = np.array([abs(f["yaw"]) if f else 0 for f in main])
    add(yaw > 0.30, "looking_away", "low", 1.5, "head turned away (|yaw| > 0.30)",
        "normal when listening to a guest; a problem only if it reads as distracted on a solo talking head")
    if any(f and f.get("blink") is not None for f in main):
        blink = np.array([(f["blink"] or 0) if f else 0 for f in main])
        jaw = np.array([(f["jaw"] or 0) if f else 0 for f in main])
        add(blink > 0.55, "eyes_closed", "medium", 2 * dt, "eyes closed for > 0.5 s",
            "avoid holding on this frame; cut or cover with b-roll")
        add((jaw > 0.55) & ~talking, "yawn_or_mouth_open", "medium", 1.0, "mouth wide open while not talking",
            "likely yawn / awkward face: cut or cover")
    sharp = np.array([f["sharp"] if f and f.get("sharp") is not None else np.nan for f in main])
    if np.isfinite(sharp).sum() > 10:
        med = np.nanmedian(sharp)
        add(np.nan_to_num(sharp, nan=med) < 0.35 * med, "blurry_face", "medium", 1.0,
            f"face sharpness < 35% of the usual ({med:.0f})", "focus hunt / motion blur: cut or use another angle")
    luma = np.array([s["luma"] for s in samples])
    add(luma < 40, "too_dark", "medium", 1.0, "frame very dark", "grade up or cut")
    add(luma > 235, "too_bright", "medium", 1.0, "frame blown out", "grade down or cut")
    motion = np.array([s["motion"] for s in samples])
    shot_ch = np.array([s["shot"] < 0.6 for s in samples])
    thr = max(np.percentile(motion, 97), np.median(motion) * 4, 6.0)
    add((motion > thr) & ~shot_ch, "big_movement", "low", 1.0, f"large movement (> {thr:.1f})",
        "fidget / someone walks in / camera bumped: check the picture")
    shots = [round(i * dt, 2) for i in np.where(shot_ch)[0]]
    return dict(issues=merge_spans(issues, 0.6), shots=shots)


# ---------------------------------------------------------------------------------------------------------- report
def step_report(ctx, probe, words, segs, sound, pauses, takes, face) -> None:
    issues = sound["issues"] + takes["issues"] + face.get("issues", [])
    for p in pauses["long"]:
        issues.append(dict(type="long_pause", cat="pause", sev="low", speaker=p["speaker"], t0=p["t0"], t1=p["t1"],
                           evidence=f"{p['length']:.2f} s quiet" + (" (after a question)" if p["after_question"] else ""),
                           suggest=f"shorten to ~{p['suggest_keep']:.2f} s, edges inside the quiet run"))
    order = {"high": 0, "medium": 1, "low": 2}
    issues.sort(key=lambda x: (x["t0"], order[x["sev"]]))
    for i, it in enumerate(issues):
        it["id"] = f"I{i + 1:04d}"
        it["t0"], it["t1"] = round(it["t0"], 2), round(it["t1"], 2)
        ctxw = [w["w"] for w in words if it["t0"] - 2.5 <= w["t0"] <= it["t1"] + 2.5]
        it["context"] = " ".join(ctxw)[:220]
    save(os.path.join(ctx.out, "issues.json"), issues)
    # readable transcript: the thing the editor reads end to end in Stage 2
    # built from the word list (each word exactly once; segment edges overlap and would print boundary words twice,
    # which reads as a fake repeat). New line on a speaker change, a pause >= 1 s, or a long line ending a sentence.
    lines, cur = [], None
    for w in sorted(words, key=lambda w: w["t0"]):
        if cur and cur["speaker"] == w["speaker"] and w["t0"] - cur["t1"] < 1.0 \
                and not (len(cur["text"]) > 300 and cur["text"][-1:] in ".?!"):
            cur["text"] += " " + w["w"]
            cur["t1"] = w["t1"]
        else:
            if cur:
                lines.append(cur)
            cur = dict(speaker=w["speaker"], t0=w["t0"], t1=w["t1"], text=w["w"])
    if cur:
        lines.append(cur)
    with open(os.path.join(ctx.out, "transcript.txt"), "w", encoding="utf-8") as f:
        f.write(f"# {os.path.basename(ctx.video)}  ({tc(probe['duration'])})  - Stage 1 transcript, un-prompted ASR.\n"
                f"# Word times can be 0.3-0.6 s off: never place a cut from these times alone.\n\n")
        for ln in lines:
            f.write(f"[{tc(ln['t0'])}] {ln['speaker']}: {ln['text']}\n")
    summary = dict(file=os.path.basename(ctx.video), duration=probe["duration"], size=f"{probe['width']}x{probe['height']}",
                   fps=probe["fps"], speakers=sorted({w["speaker"] for w in words}), words=len(words),
                   counts={c: sum(1 for i in issues if i["cat"] == c) for c in ("take", "sound", "face", "pause")},
                   high=sum(1 for i in issues if i["sev"] == "high"), sound=sound["mics"], pause_stats=pauses["stats"],
                   questions=len(takes["questions"]), shots=len(face.get("shots", [])), face_engine=face.get("engine"))
    save(os.path.join(ctx.out, "summary.json"), summary)
    speech = [dict(s=w["speaker"], a=w["t0"], b=w["t1"]) for w in words]
    try:  # relative link works from a file:// page and survives moving the project folder
        video_url = os.path.relpath(os.path.abspath(ctx.video), os.path.abspath(ctx.out)).replace("\\", "/")
    except ValueError:  # other drive: absolute file URL
        video_url = "file:///" + os.path.abspath(ctx.video).replace("\\", "/").lstrip("/")
    data = dict(summary=summary, issues=issues, speech=speech, lines=lines, shots=face.get("shots", []),
                questions=takes["questions"], video=video_url)
    tpl = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "report_template.html"), encoding="utf-8").read()
    html = tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    with open(os.path.join(ctx.out, "report.html"), "w", encoding="utf-8") as f:
        f.write(html)
    log(f"report: {len(issues)} issues ({summary['high']} high) -> {os.path.join(ctx.out, 'report.html')}")


# ------------------------------------------------------------------------------------------------------------ main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="name under projects/ (reads project.json)")
    ap.add_argument("--video")
    ap.add_argument("--mic", dest="mics", action="append", help="NAME=path[#audio_stream] (repeat per mic)")
    ap.add_argument("--out")
    ap.add_argument("--lang", default=None, help="en (default), hi, bn, ..., or auto")
    ap.add_argument("--model", default=None, help="whisper model: small.en (default for en), small, base.en")
    ap.add_argument("--beam", type=int, default=5, help="5 = accurate (default), 1 = ~2x faster")
    ap.add_argument("--threads", type=int, default=2)
    ap.add_argument("--face-fps", type=float, default=2.0)
    ap.add_argument("--long-pause", type=float, default=0.9)
    ap.add_argument("--dead-air", type=float, default=4.0)
    ap.add_argument("--skip", default="", help="comma list: face")
    ap.add_argument("--force", action="store_true", help="redo every step")
    ctx = ap.parse_args()
    if ctx.project:
        pdir = os.path.join(KIT, "projects", ctx.project)
        pj = load(os.path.join(pdir, "project.json"))
        ctx.video = ctx.video or (pj["video"] if os.path.isabs(pj["video"]) else os.path.join(pdir, pj["video"]))
        if not ctx.mics and pj.get("mics"):
            ctx.mics = [f"{k}={v if os.path.isabs(v) else os.path.join(pdir, v)}" for k, v in pj["mics"].items()]
        ctx.lang = ctx.lang or pj.get("language", "en")
        ctx.out = ctx.out or os.path.join(pdir, "analysis")
    if not ctx.video or not ctx.out:
        ap.error("give --project, or --video and --out")
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg / ffprobe not found on PATH (run setup)")
    ctx.work = os.path.join(ctx.out, "work")
    os.makedirs(ctx.work, exist_ok=True)
    os.environ.setdefault("OMP_NUM_THREADS", str(ctx.threads))
    t0 = time.time()
    probe = step_probe(ctx)
    audio = step_audio(ctx)
    words = step_asr(ctx, audio)
    segs = load(os.path.join(ctx.out, "words.json"))["segments"]
    sound = step_sound(ctx, audio, words)
    pauses = step_pauses(ctx, audio, words, sound)
    takes = step_takes(ctx, words, segs)
    face = step_face(ctx, probe, words) if "face" not in ctx.skip else dict(engine=None, issues=[], shots=[])
    step_report(ctx, probe, words, segs, sound, pauses, takes, face)
    log(f"=== UNDERSTAND DONE in {(time.time() - t0) / 60:.1f} min -> {ctx.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
