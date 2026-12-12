<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/banner-dark.svg">
  <img alt="AI Video Edit Kit: understand first, edit second" src="docs/assets/banner-light.svg" width="100%">
</picture>

<p>
  <a href="#-quick-start"><img alt="Quick start" src="https://img.shields.io/badge/setup-one_command-EA580C?style=for-the-badge"></a>
  <img alt="Python 3.10-3.12" src="https://img.shields.io/badge/python-3.10--3.12-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="Windows | macOS | Linux" src="https://img.shields.io/badge/os-windows_|_macos_|_linux-555?style=for-the-badge">
  <img alt="CPU only" src="https://img.shields.io/badge/GPU-not_needed-16A34A?style=for-the-badge">
  <img alt="Selftest 15/15" src="https://img.shields.io/badge/selftest-15%2F15_pass-16A34A?style=for-the-badge">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-7C3AED?style=for-the-badge"></a>
</p>

**Turn raw footage into a finished film with [Claude Code](https://claude.com/claude-code): podcasts, talking heads, interviews,
trailers, Shorts, explainers and Vox-style collage videos, for any video and any brand.**

[Quick start](#-quick-start) · [How it works](#-how-it-works) · [What it finds](#-what-stage-1-finds) ·
[Skills](#-skills) · [Tools](#-tools) · [Brands](#-any-brand-any-video) · [FAQ](#-faq)

</div>

---

## ✨ Why this kit

Most AI editing jumps straight to cutting, and the first draft loses a word, cuts a question from its answer, or
keeps the take where the speaker yawned. This kit flips the order:

> **1. Understand the whole video.** &nbsp; **2. Agree the plan.** &nbsp; **3. Then edit, with gates that block mistakes.**

<table>
<tr>
<td width="33%" valign="top">

### 🔎 Understand first
Stage 1 turns raw footage into a transcript and a timeline of every problem: bad takes, bad sound, bad faces and
long pauses. You open one report page and see the whole video.

</td>
<td width="33%" valign="top">

### 🚦 Gates, not guesses
Every cut has to land on **measured silence**, never on speech-to-text timestamps alone. The final MP4 has to pass
loudness, true peak, black-frame and freeze checks. A FAIL blocks delivery.

</td>
<td width="33%" valign="top">

### 💻 Runs on a laptop
CPU only, int8 models, 2 threads, a RAM watchdog. It was built and tested on an 8 GB Windows laptop.
An offline AI voice is included, and no API key is needed.

</td>
</tr>
</table>

---

## 🚀 Quick start

**Windows**
```powershell
git clone https://github.com/saniroy3311-spec/ai-video-edit-kit.git
cd ai-video-edit-kit
powershell -ExecutionPolicy Bypass -File setup\setup.ps1 -TTS
```

**macOS / Linux**
```bash
git clone https://github.com/saniroy3311-spec/ai-video-edit-kit.git
cd ai-video-edit-kit
bash setup/setup.sh --tts
```

Setup creates a Python environment, installs the pinned packages, downloads about 2 GB of models into `models/`,
installs the Claude Code skills and the `sculta-3d` 3D CLI, and finishes with a health check.
If Python, ffmpeg, Node or git is missing, Windows setup installs it with `winget`.
Re-running setup is safe: finished steps are skipped.

**Prove it works** (about 1 minute, no footage needed):
```powershell
.venv\Scripts\python tools\selftest.py        # macOS/Linux: .venv/bin/python tools/selftest.py
```

<details>
<summary><b>Your first video</b></summary>

```powershell
.venv\Scripts\activate
python tools/new_project.py my_video --video "D:\raw\clip.mov" --brand example --type talking_head
python understand/understand.py --project my_video
start projects\my_video\analysis\report.html
```
Then open Claude Code in this folder and say what you want, for example: *"Edit my_video into a 5-minute YouTube
video plus 4 Shorts."* Claude follows [`AGENTS.md`](AGENTS.md) and [`docs/PROCESS.md`](docs/PROCESS.md).

Two mics? Add `--mic HOST=host.wav --mic GUEST=guest.wav`. Another language? Add `--lang hi` (or `auto`).
</details>

---

## 🧭 How it works

```mermaid
flowchart LR
    A["🎞️ Raw video"] --> B["1 · Understand<br/>transcript + problems"]
    B --> C["2-5 · Plan<br/>story map · cuts · screens"]
    C --> D{"👤 You approve<br/>KEEP / CUT words"}
    D --> E["7 · Creative<br/>intro · style · trailer · Shorts"]
    E --> F{"👤 You approve<br/>the look"}
    F --> G["9-10 · Build<br/>picture · sound · captions"]
    G --> H{"👤 Ready for review"}
    H --> I["11 · Render"]
    I --> J["12 · QA gate<br/>-14 LUFS · TP · black"]
    J --> K["✅ Deliver"]
    style D fill:#FDE7D8,stroke:#EA580C
    style F fill:#FDE7D8,stroke:#EA580C
    style H fill:#FDE7D8,stroke:#EA580C
    style J fill:#DCFCE7,stroke:#16A34A
```

| Stage | What happens | Output |
|---|---|---|
| **0** | Start a project | `projects/<name>/project.json` |
| **1** | **Turn the video into text and data** (automatic) | transcript, problems, `report.html` |
| **2** | Read the whole video like a script | story map: chapters, MUST-KEEP moments, Q&A pairs |
| **3-4** | Review every problem, decide cut or keep, set pause lengths, run the cut gate | `edit_decisions.json` + gate PASS |
| **5** | Pick the screen layout for each moment | `screen_plan.json` |
| **6** | **You approve** the exact KEEP / CUT words | |
| **7-8** | Intro, animation style, captions, music, trailer and Shorts picks; **you approve** the look | `creative_plan.md` |
| **9-11** | Picture, sound, build, **ready for review**, render | MP4 |
| **12** | Final QA gate | PASS / FAIL |
| **13-15** | Deliver, apply client changes with a zero-regression check, record lessons | `final/` |

Full playbook: [`docs/PROCESS.md`](docs/PROCESS.md)

---

## 🔬 What Stage 1 finds

<img alt="Stage 1 report: timeline lanes, problem list, transcript" src="docs/assets/report.png" width="100%">

| Problem | How it is found |
|---|---|
| 🎬 **Bad takes**: repeats, false starts, "let me say that again" | a transcript made without hints (so the ASR doesn't invent repeats), repeated-phrase and retake-cue detection |
| 💬 Fillers, stutters, unclear words | words and their confidence scores |
| 🔊 **Bad sound**: recording holes, clipping, bumps and pops, noise, people talking over each other | a 10 ms loudness envelope **per mic** |
| ⏸️ Long pauses, and **how long to keep** each one | measured quiet stretches plus each speaker's own rhythm |
| 🙂 **Bad faces**: no face, cut off, eyes closed, yawn, blurry, dark, looking away, big movement | MediaPipe face landmarks at 2 fps |
| 🎥 Camera and shot changes | frame histograms |
| ❓ Questions, so each one keeps its answer | the transcript, matched across speakers |
| 🎙️ Mic bleed (the other person heard faintly on your mic) | words dropped when another mic is more than 6 dB louder |

---

## 🧩 Skills

`setup` installs these skills into Claude Code, each from its author's own repository, so you always get the
original. All sources and licenses are listed in [`skills/SKILLS.json`](skills/SKILLS.json) and
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

| Area | Skills |
|---|---|
| ✂️ **Edit / Shorts** | `video-edit` · `video-understand` · `claude-shorts` · `ghost-editor` |
| 🎨 **Motion / collage** | `remotion-best-practices` · `vox-director` · `vox-explainer` · `bang-motion` · `anatomy` · `unslop` |
| 🧊 **3D** | `threejs-fundamentals` · `threejs-animation` · `threejs-lighting` · `threejs-shaders` · `threejs-react-three-fiber` · `gsap-core` · `gsap-timeline` · `cast` · **`sculta`** (headless 3D modeling for AI, a Blender alternative) |
| 🔊 **Sound** | `music` · `sound-effects` |
| 🛠️ **Tools** | `ffmpeg` |

---

## 🛠️ Tools

| Command | What it does |
|---|---|
| `python understand/understand.py --project X` | Stage 1. Add `--beam 1` for about 2x speed, `--skip face`, or `--force` to redo |
| `python tools/new_project.py X --video ...` | creates a new project folder |
| `python tools/cut_gate.py --project X` | checks that every cut edge lands on silence (FAIL blocks) |
| `python tools/qa_final.py film.mp4` | the delivery gate: loudness, true peak, black frames, freezes |
| `python tools/tts.py "text" -o vo.wav` | offline AI voice (Kokoro or Piper), no key needed |
| `ffmpeg -i in.wav -af arnndn=m=models/denoise/cb.rnnn out.wav` | speech denoise |
| `sculta-3d ...` | 3D props and models for AI-built scenes |
| `tools/safe.ps1 -Name X -Exe python -ArgList ...` | runs a heavy step without freezing an 8 GB laptop |
| `python tools/doctor.py` · `python tools/selftest.py` | shows what is missing and how to fix it · proves everything works |

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/selftest-dark.svg">
  <img alt="selftest output: 15 of 15 checks pass" src="docs/assets/selftest-light.svg" width="620">
</picture>
</div>

---

## 🎨 Any brand, any video

- **Brand:** copy `brands/_template/` to `brands/<yours>/` and fill in `brand.json` (colours, fonts, logo, captions, cards,
  intro and outro, music rules, editorial rules, export). Every stage reads it. See the demo in
  [`brands/example/`](brands/example/) and the guide in [`docs/BRANDS.md`](docs/BRANDS.md).
- **Video type:** `--type podcast | talking_head | interview | shorts_only | trailer | explainer | vox_collage | product_promo | vlog`
- **Style:** 8 looks with their rules in [`references/STYLES.md`](references/STYLES.md): editorial explainer, Vox collage,
  podcast trailer, clip Shorts, product promo, UGC hook, kids education, 3D cinematic.

---

## 📦 What gets installed

| Piece | Why | Size |
|---|---|---|
| Python `.venv` + pinned packages | speech to text, face scan, audio analysis, QA | ~700 MB |
| faster-whisper `small.en` · `small` · `base.en` | word-timed speech to text (English and 90+ other languages) | ~1.1 GB |
| Silero VAD | speech / silence detection | built in |
| MediaPipe face landmarker + YuNet | eyes closed, yawn, look-away, blur | ~4 MB |
| RNNoise models | denoise in ffmpeg | tiny |
| Kokoro + Piper (`-TTS`) | offline AI narration | ~180 MB |
| `.venv-ml` (`-ML`, optional) | whisperX exact word alignment + pyannote "who speaks when" | ~2.5 GB |

<details>
<summary><b>Speaker diarization (only for one mixed audio track)</b></summary>

If each person has their own mic, you don't need this. If everyone is on one track:
1. Run `setup.ps1 -ML`.
2. Make a free Hugging Face account, create a read token, and accept the terms of
   `pyannote/speaker-diarization-3.1` and `pyannote/segmentation-3.0`.
3. Run `setx HF_TOKEN <token>` (then open a new terminal), followed by
   `.venv-ml\Scripts\python tools/align_whisperx.py --analysis projects/<name>/analysis --diarize --speakers 2`
</details>

<details>
<summary><b>Folder layout</b></summary>

```
understand/   Stage 1 tool + report template
tools/        project, gates, QA, voice, doctor, selftest, safe runner
setup/        setup.ps1 / setup.sh, requirements + constraints, model and skill installers
models/       downloaded models (not in git)
skills/       skill manifest (+ the MIT skills shipped here)
references/   style library, presets, sound guide, CC0 sound effects
brands/       _template + example
docs/         PROCESS, BRANDS, LESSONS, README artwork
projects/     one folder per video (never in git)
```
</details>

---

## ❓ FAQ

**Is it free?** Yes. The kit is MIT-licensed, and every bundled model and tool is free to use. Some optional skills can call
paid cloud APIs (for example ElevenLabs or Atlas Cloud), but only if you give them your own key.

**Can I change it?** Clone or fork it and change your copy as much as you like. This repository itself is maintained by its
owner: issues and pull requests are welcome, and the owner reviews and merges them.

**Do I need a GPU?** No. Everything runs on CPU. A 58-second clip takes about 1 minute in Stage 1 on a laptop.

**Where is my footage stored?** Only on your machine. `projects/`, `models/` and all media are git-ignored.

**Which languages?** English by default. Add `--lang hi` / `bn` / `es` ... or `auto` to use the multilingual model.

---

## 📜 License

The kit's own code and docs are under the [MIT license](LICENSE). Skills, models and sound effects keep their own
licenses: see [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

<div align="center"><sub>Built with Claude Code · understand first, edit second</sub></div>
