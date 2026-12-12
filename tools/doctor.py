"""Check that this machine has everything the kit needs. Prints a table and the fix for each missing piece.

    python tools/doctor.py          (run with the kit's .venv python for the package checks)
"""
from __future__ import annotations

import importlib
import os
import shutil
import subprocess
import sys

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WIN = os.name == "nt"
rows: list[tuple[str, bool, str, str]] = []


def add(name: str, ok: bool, info: str, fix: str = "") -> None:
    rows.append((name, ok, info, fix))


def ver(cmd: list[str]) -> str | None:
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    try:
        r = subprocess.run([exe] + cmd[1:], capture_output=True, text=True, timeout=20)
        return (r.stdout or r.stderr).strip().splitlines()[0][:60]
    except Exception:  # noqa: BLE001
        return "found"


def main() -> int:
    py = sys.version_info
    add("python 3.10-3.12", (3, 10) <= py[:2] <= (3, 12), sys.version.split()[0], "install Python 3.11")
    in_venv = sys.prefix != sys.base_prefix
    add("kit .venv active", in_venv, sys.prefix, "run with .venv\\Scripts\\python (setup creates it)")
    for exe, fix in (("ffmpeg", "winget install Gyan.FFmpeg  |  brew install ffmpeg  |  apt install ffmpeg"),
                     ("ffprobe", "comes with ffmpeg"), ("node", "install Node.js 20+ (Remotion, HyperFrames, sculta)"),
                     ("git", "install git"), ("sculta-3d", "npm i -g sculta-3d  (3D modeling CLI for AI, Blender alternative)")):
        v = ver([exe, "-version" if exe.startswith("ff") else "--version"])
        add(exe, bool(v), v or "missing", fix)
    for mod, why in (("faster_whisper", "speech to text"), ("mediapipe", "face scan"), ("cv2", "frames"),
                     ("librosa", "audio"), ("soundfile", "audio io"), ("pyloudnorm", "loudness"),
                     ("noisereduce", "denoise"), ("scenedetect", "shot changes"), ("huggingface_hub", "model download"),
                     ("kokoro_onnx", "AI voice (optional)"), ("piper", "AI voice (optional)")):
        try:
            m = importlib.import_module(mod)
            add(f"py: {mod}", True, f"{getattr(m, '__version__', 'ok')}  ({why})")
        except Exception as e:  # noqa: BLE001
            add(f"py: {mod}", False, f"{type(e).__name__} ({why})", "pip install -r setup/requirements.txt (+ -tts.txt)")
    ml = os.path.join(KIT, ".venv-ml", "Scripts" if WIN else "bin", "python" + (".exe" if WIN else ""))
    add(".venv-ml (whisperX, optional)", os.path.isfile(ml), ml if os.path.isfile(ml) else "not created",
        "setup -ML  (only for one mixed track with 2+ speakers / exact word alignment)")
    r = subprocess.run([sys.executable, os.path.join(KIT, "setup", "download_models.py"), "--check"],
                       capture_output=True, text=True)
    last = (r.stdout.strip().splitlines() or ["?"])[-1]
    add("models/ (core)", r.returncode == 0, last, "python setup/download_models.py [--tts] [--ml]")
    r = subprocess.run([sys.executable, os.path.join(KIT, "setup", "install_skills.py"), "--check"],
                       capture_output=True, text=True)
    add("Claude skills", r.returncode == 0, r.stdout.strip()[:110], "python setup/install_skills.py")
    try:
        if WIN:
            out = subprocess.run(["powershell", "-NoProfile", "-Command",
                                  "(Get-CimInstance Win32_OperatingSystem | ForEach-Object { '{0} {1}' -f $_.TotalVisibleMemorySize,$_.FreePhysicalMemory })"],
                                 capture_output=True, text=True, timeout=30).stdout.split()
            tot, free = int(out[0]) / 1048576, int(out[1]) / 1048576
        else:
            pages = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
            tot, free = pages / 2**30, os.sysconf("SC_AVPHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30
        add("RAM", tot >= 7, f"{tot:.1f} GB total, {free:.1f} GB free",
            "8 GB works: run heavy steps via tools/safe.ps1, one model at a time")
    except Exception:  # noqa: BLE001
        pass
    du = shutil.disk_usage(KIT)
    add("disk free", du.free > 20e9, f"{du.free / 1e9:.0f} GB", "keep > 20 GB free for renders")
    w = max(len(r[0]) for r in rows)
    bad = 0
    for name, ok, info, fix in rows:
        print(f"  [{'ok' if ok else '--'}] {name:<{w}}  {info}" + ("" if ok else f"\n        fix: {fix}"))
        bad += (not ok) and not any(x in name for x in ("optional", "kokoro", "piper", ".venv-ml"))
    print("READY" if not bad else f"{bad} required item(s) missing")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
