# Third-party notices

The kit's own code is MIT (see `LICENSE`). Everything below belongs to its authors and keeps its own license.

## Skills
Most skills are **not stored here**: `setup/install_skills.py` clones each one from its author's repository at setup time.
The two shipped in `skills/` keep their own `LICENSE` file.

| Skill | Source | License |
|---|---|---|
| ghost-editor | shipped in `skills/ghost-editor/` | MIT (see its LICENSE) |
| vox-explainer | shipped in `skills/vox-explainer/` | MIT (see its LICENSE) |
| anatomy | github.com/wheresryan22/anatomy | MIT |
| bang-motion | github.com/bangtutorial/bang-motion | MIT |
| claude-shorts | github.com/AgriciDaniel/claude-shorts | MIT |
| vox-director | github.com/Alisa0808/vox-director | MIT |
| unslop | github.com/heydamir/unslop | CC BY 4.0 |
| sculta | github.com/wrong-nebula/sculta | GPL-3.0 |
| cast | github.com/AThevon/genjutsu | see upstream |
| ffmpeg | github.com/digitalsamba/claude-code-video-toolkit | MIT |
| gsap-core, gsap-timeline | github.com/greensock/gsap-skills | MIT |
| threejs-* (5) | github.com/cloudai-x/threejs-skills | MIT |
| remotion-best-practices | github.com/remotion-dev/skills | see upstream (Remotion has its own company license for the library) |
| video-edit, video-understand, music, sound-effects | github.com/calesthio/OpenMontage | AGPL-3.0 |

## Models (downloaded by `setup/download_models.py`, not stored in git)
| Model | Source | License |
|---|---|---|
| faster-whisper small.en / small / base.en | huggingface.co/Systran | MIT (Whisper weights: OpenAI, MIT) |
| Silero VAD (inside faster-whisper) | github.com/snakers4/silero-vad | MIT |
| MediaPipe face landmarker | storage.googleapis.com/mediapipe-models | Apache-2.0 |
| YuNet face detector | github.com/opencv/opencv_zoo | MIT |
| RNNoise models (`*.rnnn`) | github.com/richardpl/arnndn-models | see upstream |
| Kokoro 82M (int8) + voices | github.com/thewh1teagle/kokoro-onnx | Apache-2.0 |
| Piper en_US-lessac-medium | huggingface.co/rhasspy/piper-voices | see the voice's MODEL_CARD |
| wav2vec2 base 960h | download.pytorch.org (torchaudio) | MIT (fairseq) |

## Sound effects (`references/sound/sfx/`)
All files there are **CC0 (public domain)**. Authors and links are in `references/sound/sfx/cc0/SOURCES.md` and
`references/sound/sfx/cc0_bank/manifest.json`. Credit is not required, but it is appreciated.
