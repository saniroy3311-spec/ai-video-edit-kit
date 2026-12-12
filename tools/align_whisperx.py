"""OPTIONAL (heavy, torch): exact word alignment + speaker diarization with whisperX. Runs in .venv-ml only.

    .venv-ml\\Scripts\\python tools/align_whisperx.py --analysis projects/x/analysis [--diarize --speakers 2]

Reads Stage 1 analysis/words.json (+ the MAIN mic wav) and writes analysis/words_aligned.json:
  - word times re-aligned with wav2vec2 (models/torch, offline after setup --ml)
  - with --diarize: each word gets SPEAKER_00 / SPEAKER_01 ... (pyannote). Needs a free Hugging Face token in
    HF_TOKEN and the model terms accepted once at https://hf.co/pyannote/speaker-diarization-3.1 (and its
    segmentation model). Use this only when everyone is on ONE mixed audio track; separate mics need none of this.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("TORCH_HOME", os.path.join(KIT, "models", "torch"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--analysis", required=True)
    ap.add_argument("--mic", default="MAIN")
    ap.add_argument("--diarize", action="store_true")
    ap.add_argument("--speakers", type=int, default=None)
    a = ap.parse_args()
    import torch
    import whisperx
    torch.set_num_threads(2)
    wj = json.load(open(os.path.join(a.analysis, "words.json"), encoding="utf-8"))
    wav = os.path.join(a.analysis, "work", f"{a.mic}.wav")
    audio = whisperx.load_audio(wav)
    segs = [dict(start=s["t0"], end=s["t1"], text=s["text"]) for s in wj["segments"] if s["speaker"] == a.mic]
    model, meta = whisperx.load_align_model(language_code=(wj.get("lang") or "en").split("-")[0], device="cpu")
    out = whisperx.align(segs, model, meta, audio, device="cpu", return_char_alignments=False)
    if a.diarize:
        tok = os.environ.get("HF_TOKEN")
        if not tok:
            sys.exit("set HF_TOKEN (free Hugging Face token) and accept the pyannote model terms first")
        from whisperx.diarize import DiarizationPipeline
        dia = DiarizationPipeline(token=tok, device="cpu")  # whisperx 3.8 / pyannote 4: "token", not "use_auth_token"
        segs_df = dia(audio, num_speakers=a.speakers)
        if isinstance(segs_df, tuple):  # (DataFrame, embeddings) when return_embeddings=True
            segs_df = segs_df[0]
        out = whisperx.assign_word_speakers(segs_df, out)
    words = [dict(speaker=w.get("speaker", a.mic), t0=round(w["start"], 3), t1=round(w["end"], 3), w=w["word"],
                  p=round(w.get("score", 0), 3)) for s in out["segments"] for w in s.get("words", []) if "start" in w]
    json.dump(dict(source="whisperx", words=words), open(os.path.join(a.analysis, "words_aligned.json"), "w",
                                                         encoding="utf-8"), indent=1)
    print(f"aligned {len(words)} words -> words_aligned.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
