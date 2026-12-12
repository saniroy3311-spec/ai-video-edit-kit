# Style 02: Vintage Scrapbook Collage (v4 / v5 / v6)

- **Reference Videos (`style_ref_v4/`):** `ref1.mp4` (16:9 Tang dynasty), `ref2.mp4` (9:16 What is money?), `ref3.mp4` (16:9 Mexican food) + `*_sheet.jpg` + `frames/`
- **Engine Reference (`vox_director/`):** `vox-director` skill, scripts, examples
- **Playbook:** [`COLLAGE_SCRAPBOOK_STYLE_PLAYBOOK.md`](../../COLLAGE_SCRAPBOOK_STYLE_PLAYBOOK.md)
- **Active Code Implementation:** `remotion/src/trailer4/` (9:16 `IGKTrailerV4Vertical`) & `remotion/src/trailer4wide/` (16:9 `IGKTrailerV4Wide`) + `trailer/make_collage_assets_v4.py`

## Visual Signature
- **Beat structure:** 2-shot beats every ~4â€“5 s (`wide + headline plate` -> `detail cut-in` with hard cut, no flash).
- **Materiality:** Real paper swatches (`card_cream`, `card_white`, `paper_cobalt`, `paper_crimson`, `paper_plum`, `newsprint`), torn edges, tape corners, stickers, marquee bulbs, halftone poster walls.
- **v5/v6 Polish:** Smooth motion (`jit` zeroed, `twos` identity), static grain to last frame, Anton headlines on white + vivid accent plates, clean outlined current-word captions, confetti clear zones over faces/titles.
- **Sound Pairing:** See [`04_SOUND_AND_SFX/SOUND_DESIGN_GUIDE.md`](../../../04_SOUND_AND_SFX/SOUND_DESIGN_GUIDE.md) & `trailer/build_audio_v6.py` (`92â€“100 BPM`, upright piano/pizzicato, paper slaps, stamp thuds, call-sheet rip, counter ticks + ding).
