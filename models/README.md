# models/ (not in git)

Filled by `python setup/download_models.py [--tts] [--ml]` (the setup script runs it). `--check` lists what is here.

| Folder | Model | Size | Used by |
|---|---|---|---|
| `whisper/small.en` | faster-whisper small, English | ~480 MB | Stage 1 speech to text (default) |
| `whisper/small` | faster-whisper small, multilingual (hi, bn, ...) | ~480 MB | `--lang hi` etc. |
| `whisper/base.en` | faster-whisper base, English | ~140 MB | quick drafts |
| `face/face_landmarker.task` | MediaPipe face landmarks + blendshapes | ~4 MB | Stage 1 face scan |
| `face/face_detection_yunet_2023mar.onnx` | OpenCV YuNet face boxes | ~0.3 MB | fallback face scan |
| `denoise/*.rnnn` | RNNoise speech denoise models | tiny | `ffmpeg -af arnndn=m=models/denoise/cb.rnnn` |
| `tts/kokoro/` | Kokoro 82M (int8) + voices | ~115 MB | `tools/tts.py` (offline AI voice) |
| `tts/piper/` | Piper en_US-lessac-medium | ~63 MB | `tools/tts.py --engine piper` |
| `torch/hub/checkpoints/` | wav2vec2 base 960h | ~360 MB | `tools/align_whisperx.py` (optional, .venv-ml) |

Speech/silence detection (Silero VAD) ships inside faster-whisper. Speaker diarization (pyannote) is downloaded by
whisperX on first use and needs `HF_TOKEN` (see README).
