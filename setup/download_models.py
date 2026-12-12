"""Download every model the kit uses into  models/  (git-ignored; GitHub cannot hold files > 100 MB).

    python setup/download_models.py --check          # what is present / missing (no network)
    python setup/download_models.py                  # core: whisper + face + denoise
    python setup/download_models.py --tts            # + offline AI voices (Kokoro, Piper)
    python setup/download_models.py --ml             # + wav2vec2 alignment model for whisperX (.venv-ml)
    python setup/download_models.py --all

Whisper models are copied from the local Hugging Face cache when they are already there (no re-download).
Everything is resumable: a file that is already complete is skipped. A manifest is written to models/MANIFEST.json.
Standard library only (+ huggingface_hub if installed), so it runs before the venv exists.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.request

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODELS = os.path.join(KIT, "models")

HF = "https://huggingface.co"
# group -> list of (local relative path, url)  OR  ("hf", repo_id, local dir, [files])
WHISPER = [
    # name used by tools          HF repo                          files
    ("whisper/small.en", "Systran/faster-whisper-small.en", ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]),
    ("whisper/small", "Systran/faster-whisper-small", ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]),
    ("whisper/base.en", "Systran/faster-whisper-base.en", ["config.json", "model.bin", "tokenizer.json", "vocabulary.txt"]),
]
FILES = {
    "face": [
        ("face/face_landmarker.task",
         "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task"),
        ("face/face_detection_yunet_2023mar.onnx",
         "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx"),
    ],
    # RNNoise models for ffmpeg's  arnndn=m=models/denoise/cb.rnnn  (speech denoise, tiny, CPU)
    "denoise": [(f"denoise/{n}.rnnn", f"https://raw.githubusercontent.com/richardpl/arnndn-models/master/{n}.rnnn")
                for n in ("cb", "mp", "sh", "bd", "lq", "std")],
    "tts": [
        ("tts/kokoro/kokoro-v1.0.int8.onnx",
         "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx"),
        ("tts/kokoro/voices-v1.0.bin",
         "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin"),
        ("tts/piper/en_US-lessac-medium.onnx",
         f"{HF}/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx"),
        ("tts/piper/en_US-lessac-medium.onnx.json",
         f"{HF}/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json"),
    ],
}
# whisperX alignment model (torchaudio pipeline WAV2VEC2_ASR_BASE_960H); stored where TORCH_HOME=models/torch finds it
ML = [("torch/hub/checkpoints/wav2vec2_fairseq_base_ls960_asr_ls960.pth",
       "https://download.pytorch.org/torchaudio/models/wav2vec2_fairseq_base_ls960_asr_ls960.pth")]


def human(n: float) -> str:
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.0f} {u}"
        n /= 1024
    return f"{n:.1f} TB"


def fetch(url: str, dst: str) -> None:
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    part = dst + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(url, headers={"User-Agent": "ai-video-edit-kit/1.0"})
    if have:
        req.add_header("Range", f"bytes={have}-")
    with urllib.request.urlopen(req, timeout=60) as r:
        if have and r.status != 206:  # server ignored the range: start over
            have = 0
        total = int(r.headers.get("Content-Length") or 0) + have
        with open(part, "ab" if have else "wb") as f:
            done, last = have, -1
            while True:
                buf = r.read(1 << 20)
                if not buf:
                    break
                f.write(buf)
                done += len(buf)
                pct = int(done * 100 / total) if total else 0
                if pct // 10 != last:
                    last = pct // 10
                    print(f"    {os.path.basename(dst)}: {human(done)} / {human(total)}", flush=True)
    os.replace(part, dst)


def hf_cache_snapshot(repo: str) -> str | None:
    root = os.path.join(os.environ.get("HF_HOME", os.path.join(os.path.expanduser("~"), ".cache", "huggingface")),
                        "hub", "models--" + repo.replace("/", "--"), "snapshots")
    if not os.path.isdir(root):
        return None
    for snap in sorted(os.listdir(root), reverse=True):
        p = os.path.join(root, snap)
        if os.path.isfile(os.path.join(p, "model.bin")):
            return p
    return None


def get_whisper(rel: str, repo: str, files: list[str]) -> None:
    dst = os.path.join(MODELS, rel)
    if all(os.path.isfile(os.path.join(dst, f)) for f in files):
        print(f"  ok  {rel}")
        return
    os.makedirs(dst, exist_ok=True)
    snap = hf_cache_snapshot(repo)
    for f in files:
        out = os.path.join(dst, f)
        if os.path.isfile(out):
            continue
        src = os.path.join(snap, f) if snap else None
        if src and os.path.exists(src):
            print(f"  copy {rel}/{f} (from local HF cache)")
            shutil.copyfile(os.path.realpath(src), out)
        else:
            print(f"  get  {rel}/{f}")
            fetch(f"{HF}/{repo}/resolve/main/{f}", out)


def get_file(rel: str, url: str) -> None:
    dst = os.path.join(MODELS, rel)
    if os.path.isfile(dst) and os.path.getsize(dst) > 0:
        print(f"  ok  {rel}")
        return
    print(f"  get  {rel}")
    fetch(url, dst)


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def wanted(args) -> list[tuple[str, str]]:
    groups = ["whisper", "face", "denoise"]
    if args.tts or args.all:
        groups.append("tts")
    if args.ml or args.all:
        groups.append("ml")
    return groups


def expected(groups: list[str]) -> list[str]:
    out = []
    for g in groups:
        if g == "whisper":
            out += [os.path.join(rel, f) for rel, _, fs in WHISPER for f in fs]
        elif g == "ml":
            out += [rel for rel, _ in ML]
        else:
            out += [rel for rel, _ in FILES[g]]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="only report present/missing")
    ap.add_argument("--tts", action="store_true")
    ap.add_argument("--ml", action="store_true")
    ap.add_argument("--all", action="store_true")
    args = ap.parse_args()
    groups = wanted(args) if not args.check else ["whisper", "face", "denoise", "tts", "ml"]
    if args.check:
        missing = 0
        for g in groups:
            for rel in expected([g]):
                p = os.path.join(MODELS, rel)
                ok = os.path.isfile(p)
                missing += (not ok) and g in ("whisper", "face", "denoise")
                print(f"  [{'x' if ok else ' '}] {g:8s} {rel}  {human(os.path.getsize(p)) if ok else 'MISSING'}")
        print("core models complete" if not missing else f"{missing} core model files missing -> run setup")
        return 1 if missing else 0
    errors = []
    for g in groups:
        print(f"[{g}]")
        try:
            if g == "whisper":
                for rel, repo, files in WHISPER:
                    get_whisper(rel, repo, files)
            elif g == "ml":
                for rel, url in ML:
                    get_file(rel, url)
            else:
                for rel, url in FILES[g]:
                    get_file(rel, url)
        except Exception as e:  # keep going; report at the end
            errors.append(f"{g}: {e}")
            print(f"  ERROR {e}")
    manifest = {}
    for rel in expected(groups):
        p = os.path.join(MODELS, rel)
        if os.path.isfile(p):
            manifest[rel.replace(os.sep, "/")] = {"bytes": os.path.getsize(p),
                                                  "sha256": sha256(p) if os.path.getsize(p) < 2e9 else None}
    old = {}
    mpath = os.path.join(MODELS, "MANIFEST.json")
    if os.path.isfile(mpath):
        old = json.load(open(mpath, encoding="utf-8"))
    old.update(manifest)
    json.dump(old, open(mpath, "w", encoding="utf-8"), indent=1)
    total = sum(v["bytes"] for v in old.values())
    print(f"models/: {len(old)} files, {human(total)}" + (f"; {len(errors)} errors: {errors}" if errors else ""))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
