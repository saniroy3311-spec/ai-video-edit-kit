# Style 05: Kids Educational Animation (Zik & Zoey Chess Series)

**Primary Skills:** `flow-chess-video`, `3d-animation-short-generator`
**Mandatory Rules:** [`../../AGENTS.md`](../../AGENTS.md) (Project `Chess Foundation` only, Omni Flash 1.2, 360p, x1, strict credit caps).

## Reference Files (`refs/`)
- `01_chess4life_original_curriculum_16x9.mp4` — Original Chess4Life curriculum pacing reference (404s, 1080p, 24fps).
- `02_chess_lesson_3_rooks_flow_1080p.mp4` — Completed Lesson 3 ("Rooks") Google Flow master (89.3s, 1080p, 24fps, captioned).

## Visual & Motion Rules
- Warm, clear, unhurried storytelling (`en-US-AvaNeural` at `-10%` rate when using TTS, or Flow native character scenes) with clean outlined captions (never opaque boxes).
- Consistent character sheets (`assets/`), clean wood chessboards (`assets/scripts/generate_board_wood.py`), and `1.6-2.4s` interactive pauses so kids can think and answer.

## Sound Rules (for AI Learning)
- Gentle warm playful underscore (`-22 dB` under voice), never aggressive bass or harsh glitch SFX.
- Rewarding game/educational SFX (`03_SOUND_AND_SFX_LIBRARY/sfx/08_Kids_Educational_Game/`): `correct_ding`, `oops_boing`, `count_1..5`, `finale_fanfare`, `tap_light`, `tap_dark`, `whoosh_magic`.
