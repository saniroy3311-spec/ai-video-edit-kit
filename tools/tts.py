"""Offline AI voice (text to speech) for narration, trailer VO, temp voice-over. Runs on CPU, no internet, no key.

    python tools/tts.py "Every mistake is a lesson." -o vo.wav                     # Kokoro, voice af_heart
    python tools/tts.py --file script.txt -o vo.wav --voice am_michael --speed 0.95
    python tools/tts.py "Hello" -o hi.wav --engine piper                           # Piper en_US-lessac-medium
    python tools/tts.py --list                                                     # Kokoro voice names

Models: models/tts/ (python setup/download_models.py --tts). Kokoro: af_* / am_* US, bf_* / bm_* UK voices.
Disclose synthetic voices where the platform asks (YouTube "altered or synthetic content").
"""
from __future__ import annotations

import argparse
import os
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTS = os.path.join(KIT, "models", "tts")


def kokoro(text: str, out: str, voice: str, speed: float, lang: str) -> None:
    import soundfile as sf
    from kokoro_onnx import Kokoro
    k = Kokoro(os.path.join(TTS, "kokoro", "kokoro-v1.0.int8.onnx"), os.path.join(TTS, "kokoro", "voices-v1.0.bin"))
    audio, sr = k.create(text, voice=voice, speed=speed, lang=lang)
    sf.write(out, audio, sr)


def piper(text: str, out: str, voice: str) -> None:
    import wave
    from piper import PiperVoice
    model = os.path.join(TTS, "piper", (voice if voice.endswith(".onnx") else "en_US-lessac-medium.onnx"))
    v = PiperVoice.load(model)
    with wave.open(out, "wb") as w:
        if hasattr(v, "synthesize_wav"):
            v.synthesize_wav(text, w)
        else:
            v.synthesize(text, w)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text", nargs="?")
    ap.add_argument("--file")
    ap.add_argument("-o", "--out", default="tts.wav")
    ap.add_argument("--engine", choices=["kokoro", "piper"], default="kokoro")
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--lang", default="en-us")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    if a.list:
        from kokoro_onnx import Kokoro
        k = Kokoro(os.path.join(TTS, "kokoro", "kokoro-v1.0.int8.onnx"), os.path.join(TTS, "kokoro", "voices-v1.0.bin"))
        print(" ".join(sorted(k.get_voices())))
        return 0
    text = open(a.file, encoding="utf-8").read() if a.file else a.text
    if not text:
        ap.error("give text or --file")
    if a.engine == "kokoro":
        kokoro(text, a.out, a.voice, a.speed, a.lang)
    else:
        piper(text, a.out, a.voice if a.voice != "af_heart" else "")
    print(f"wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
