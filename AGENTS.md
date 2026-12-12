# AI Video Edit Kit - Agent Router (`AGENTS.md`)

You are editing videos with this kit. Read this first, then `docs/PROCESS.md` (the stages) and `docs/LESSONS.md`.

## 1. Boot (cheap)
1. `python tools/doctor.py` if the machine is new or something fails; `python tools/selftest.py` proves the tools work (15/15).
2. Find the project: `projects/<name>/project.json` (type, brand, files, language, platforms) and `brands/<brand>/brand.json`.
3. Look at `projects/<name>/plan/` to see which stage it is in.

## 2. Always follow the process (docs/PROCESS.md)
Understand first, edit second:
`new_project` -> **Stage 1 `understand/understand.py`** -> read the whole transcript -> review problems ->
cut / keep decisions + `tools/cut_gate.py` -> screen plan -> **user OK on KEEP/CUT words** -> creative plan ->
**user OK on the look** -> build -> **READY FOR REVIEW** -> render -> `tools/qa_final.py` -> deliver -> notes.

## 3. Skill routing (`setup/install_skills.py` installs them; sources in `skills/SKILLS.json`)
Load a skill only when the task needs it. `claude-shorts` loads as `shorts`; `openmontage-sound-effects` as `sound-effects`.
- **Edit / cut / podcast / trailer / Shorts:** `video-edit`, `video-understand`, `claude-shorts`, `ghost-editor`
- **Copy a reference video's style:** `references/STYLES.md` + `video-understand`
- **Motion graphics / Remotion / Vox collage:** `remotion-best-practices`, `anatomy`, `bang-motion`, `vox-explainer`,
  `vox-director`, `unslop`
- **3D / Three.js / GSAP / 3D models:** `threejs-*`, `gsap-core`, `gsap-timeline`, `cast`,
  `sculta` (headless 3D modeling for AI - a Blender alternative; CLI `sculta-3d`, MCP `sculta-3d-mcp`)
- **Sound / SFX / music / mix:** `references/sound/SOUND_DESIGN_GUIDE.md`, `sound-effects`, `music`
- **Tools:** `ffmpeg`

## 4. Hard rules
- **RAM (8 GB machines):** heavy jobs through `tools/safe.ps1` (RAM gate, 2 threads, watchdog). One model at a time.
  Never decode raw 4K in Remotion. Whisper small only (medium/large need more RAM than an 8 GB laptop has free).
- **Cuts:** every edge on measured silence on the speaker's own mic (`tools/cut_gate.py`, limit -15 dB), >= 40 ms
  before / >= 60 ms after a word. Never from ASR times alone. Same-person cut needs a layout change.
- **Never cut** a must-keep moment, an answer without its question, or half a sentence.
- **The talker is always on screen.** Captions out of faces and platform UI.
- **Client notes:** echo the exact KEEP / CUT words and get the OK before building. Zero-regression check after changes.
- **Final MP4:** -14 +-0.5 LUFS, TP <= -1 dBTP, no stray black (`tools/qa_final.py`). FAIL blocks delivery.
- **Media never goes in git** (raw/, work/, final/, models/ are ignored). Never commit secrets (`.env`, API keys).
- **Privacy:** first names only for minors; no client media in the repo.

## 5. Where things are
| Path | What |
|---|---|
| `understand/` | Stage 1 tool + report template |
| `tools/` | `new_project`, `cut_gate`, `qa_final`, `tts` (offline AI voice), `doctor`, `selftest`, `safe.ps1`, `align_whisperx` (optional) |
| `setup/` | `setup.ps1` / `setup.sh`, requirements, `download_models.py`, `install_skills.py`, `vendor_skills.py` |
| `models/` | downloaded models (git-ignored): whisper, face, denoise, tts, torch |
| `skills/` | 38 Claude Code skills (`SKILLS.json` = groups + upstream repos) |
| `references/` | style library + playbooks + contact sheets; sound guide + CC0 SFX |
| `brands/` | `_template` + `example` (made-up demo brand) |
| `engines/` | reference engines from real projects (Remotion, Shorts, Vox Shorts, talking head, mix) |
| `projects/` | one folder per video (never in git: client media, transcripts, KEEP/CUT words) |
