# Sound Design Guide & AI Audio Reference

> **Purpose:** Teach any AI agent (and editor) **how to score, spot SFX, duck dialogue, match BPM to cuts, and master audio** for every video style in this workspace (`IKG_Video_Edit` and future video projects).
> Built from our measured production pipelines (`trailer/build_audio_v6.py`, `03_REFERENCE_VIDEOS/STYLE_AND_CRAFT_RESEARCH.md` Â§C) and the installed audio/video skills (`real-sound`, `claude-motion/sound-design`, `motion-graphics/sound-effects`, `openmontage/skills/creative/sound-design.md`, `cinematic-skill/scripts/build_sfx.py`).

---

## 1. Core AI Sound Rules (Non-Negotiable)

1. **AI cannot "hear" â€” measure everything.** Never guess levels. Measure dialogue loudness, ducking ratio, silence drop RMS, and final MP4 `ebur128` integrated LUFS / True Peak (`TP <= -1.0 dBTP`).
2. **Dialogue is the spine (`0 LU`).** Normalize cleaned speech to about `-16 LUFS-S` before mixing. Everything else is mixed **relative to dialogue**:
   - **Music under speech:** `-14 to -18 LU` below dialogue (`-30 to -34 LUFS-S`), sidechained (`threshold=0.03:ratio=8:attack=20:release=350`) + `-2 to -3 dB` EQ pocket at `2â€“4 kHz`.
   - **Music in gaps / swells:** `-6 to -8 LU` below dialogue (`-22 to -24 LUFS-S`).
   - **SFX accents:** brief, dry/room-matched, `-10 to -20 LU` depending on weight (see table below).
3. **Sync ahead of the eye (`-1 to -2 frames` / `-10 to -20 ms`).** Human auditory processing is faster than visual processing. Start whooshes/slaps 1â€“2 frames **before** visual contact so the peak lands on the frame of maximum change. Always derive SFX timestamps directly from the picture EDL / TSX `at` frames (never hardcode guesses â€” see `trailer/build_audio_v6.py`).
4. **Never machine-gun repeated SFX.** Vary repeated paper slaps, ticks, clicks, and whooshes using multiple takes and `Â±3â€“5%` pitch/gain variation. Enforce a minimum spacing (`>= 1.0 s` for heavy slaps unless rapid montage).
5. **Silence is the loudest hit.** Drop music and SFX to near-silence (`-55 to -65 dBFS` room tone with `10 ms` fades) for `0.4â€“0.8 s` right before a major payoff line or logo hit.
6. **Master to `-14.0 LUFS` (`Â±0.5`), `TP <= -1.5 dBTP` (pre-AAC) -> `<= -1.0 dBTP` (post-AAC MP4).** Run 2-pass `loudnorm=I=-14:TP=-1.5:LRA=9` with `linear=true`, then re-measure the **final muxed `.mp4`**.

---

## 2. Style-to-Sound Mapping (How to Match Sound to Video Style)

| Video Style | Music Feel & Instrumentation | BPM -> 30 fps Beat Grid | Signature Foley / SFX Palette | Avoid |
|---|---|---|---|---|
| **01. Vox Editorial / Documentary Shorts** (`03_REFERENCE_VIDEOS/styles/01_vox_editorial_shorts/`) | Steady, inquisitive pulse; plucked strings, marimba, light synth/piano groove | `90â€“110 BPM` (`100 BPM = 18f/beat`) | Paper tears, highlighter marker squeak, pen scratch, typewriter clicks (every 2nd char), camera shutter bursts, soft air whooshes | Horror braams, dubstep risers, vocal lyrics |
| **02. Vintage Scrapbook Collage** (`03_REFERENCE_VIDEOS/styles/02_collage_scrapbook/`) | Warm acoustic/upright piano + plucked pizzicato -> light orchestral build | `92â€“100 BPM` (`92.3 BPM â‰ˆ 19.5f`, `100 BPM = 18f`) | Tactile paper slap/slide, cardboard flip, felt-and-wood stamp thud, call-sheet rip, tape tear, mechanical counter ticks + bell ding, celesta ting | Digital synth zaps, harsh glitch static |
| **03. Podcast Teaser / Emotional Story** (`03_REFERENCE_VIDEOS/styles/03_podcast_teaser/`) | 3-act arc: understated tension bed -> silence drop -> warm emotional piano/strings lift | `90â€“120 BPM` | Filtered soft sub-drop (HPF `28 Hz`, LPF `120 Hz`, max 2 per teaser), subtle riser cut `0.5 s` before payoff, room-reverbed curtain swish, logo whoosh + celesta ting | Loud trailer BWAAMs, over-compressed walls of sound |
| **04. 3D / Three.js / Kinetic Motion** (`03_REFERENCE_VIDEOS/styles/04_threejs_3d_cinematic/`) | Clean modern electronic / minimal ambient / percussive groove | `110â€“130 BPM` (`120 BPM = 15f/beat`) | Procedural clicks, pitch-stepped UI pops, filtered air whooshes panned with 3D motion, harmonic chimes, resonant sub-thuds | Cheap harsh 8-bit beeps, untamed high-end hiss |
| **Full Dual-Camera Podcast Episode** | Warm low-level intro/outro bed only (`-22 LU` or silent during deep dialogue) | `80â€“100 BPM` | Soft whoosh (`whoosh_soft`), soft tap (`tap_soft`), subtle shimmer (`shimmer`) on chapter/quote inserts | Constant loud music under 20+ min conversation |

**Beat Math Formula (30 fps):** `frames_per_beat = 1800 / BPM` (`90 BPM = 20f`, `100 BPM = 18f`, `120 BPM = 15f`). Cut music on 4-beat bar lines; keep dialogue edits natural (`Â±2â€“4 frames` off-beat if speech cadence demands it).

---

## 3. Visual Event -> Sound Cue & Level Matrix

| Visual Event | Recommended Local File(s) / Synth | Sync Rule (30 fps) | Level vs Dialogue | Notes |
|---|---|---|---|---|
| **Hook Paper Tear** | `references/sound/sfx/cc0_bank/paper_tear_a.mp3`, `paper_tear_b.mp3`, `paper_tear_c.mp3` | Tear `f+0`, optional soft sub-boom `f+3` | `-10 to -12 LU` | Never mask word 1 onset |
| **Card / Paper Slap-In** | `references/sound/sfx/cc0/paper_slide.mp3`, `whoosh_soft_a.mp3`, `whoosh_soft_b.mp3` | `2 frames` before contact | `-14 to -18 LU` | Alternate takes, `Â±4%` pitch, `>= 1.0 s` apart |
| **Stamp (`CANCELED` / `BACK ON`)** | `references/sound/sfx/cc0/stamp_thud.mp3` | Exact contact frame | `-6 to -8 LU` | Soft felt-wood thud, never cartoon |
| **Marker Circle / Underline / Strike** | `references/sound/sfx/cc0/marker_stroke.mp3`, `references/sound/sfx/cc0_bank/marker_squeak.mp3`, `pen_scratch.mp3` | Start `f-1`, duration = stroke frames | `-16 to -20 LU` | Trim/stretch to `8â€“18f` |
| **Typewriter Text Reveal** | `references/sound/sfx/cc0_bank/typewriter_key.mp3`, `typewriter_short.mp3` | Every 2nd char (`Â±5 ms` jitter) | `-18 to -22 LU` | Subtle, never louder than voice |
| **Counter Roll (`1 -> 25`)** | `references/sound/sfx/cc0/clock_tick.mp3` + `ding.mp3` | Ticks on twos; `ding` on final digit | Ticks `-18 LU`, Ding `-10 LU` | Step pitch slightly up |
| **Photo / Poster Shutter** | `references/sound/sfx/cc0/shutter.mp3`, `references/sound/sfx/cc0_bank/shutter_burst.mp3` | Exact beat/panel frame | `-12 to -14 LU` | Pan slightly left/right per card |
| **Panel Push / Split Wipe** | `assets/sfx/whoosh_soft.wav`, `whoosh_1.mp3`, `whoosh_air.mp3`, `whoosh_decc0.mp3` | Peak at motion midpoint | `-10 to -14 LU` | Pan tracks screen movement |
| **Riser -> Silence Drop** | `assets/sfx/riser.wav`, `riser_short.mp3`, `riser_bright.mp3`, `reverse_swell.mp3` | Cut dead `0.4â€“0.8 s` before payoff | Ramp `-24 -> -8 LU` | Clean `10 ms` fade-out into drop |
| **Payoff Chord / Emotional Turn** | `piano_stinger.mp3`, `piano_transition.mp3`, `chime_glimmer.mp3`, `chime_sparkle.mp3` | First syllable of payoff line | `-6 LU` | Warm low-shelf in Act 3 |
| **Brand Logo Sting** | `whoosh_logo.mp3` / `whoosh_soft.wav` + `bell_dingdong.mp3` / `ting_prog.mp3` / `shimmer.wav` | Music fades `1.5 s`; `ting` = logo landing + shake frame | Whoosh `-12 LU`, Ting `-8 LU` | Exact match to `LogoSting` / `EndCard` frame 7 |

---

## 4. Local Audio Inventory & Provenance

### A. Active Music Beds
- **Episode Beds (`assets/music/`):**
  - `assets/music/ikg_bed.wav` â€” main episode bed
  - `assets/music/v4_trailer_bed.wav` â€” v4 generated bed
  - `(your licensed music) conversation_warm_bed.mp3` â€” warm podcast conversation bed
  - `(your licensed music) outro_uplifting.mp3` â€” outro bed
  - `(your licensed music) trailer_emotional_build.mp3` â€” emotional piano build (`M_PIANO` in `build_audio_v6.py`)
- **Trailer Music Candidates (`04_SOUND_AND_SFX/sound_candidates/music/`, profiles in `profiles.json`):**
  - `gaining_steam_jkeller.mp3` (`108.5 s`, `92.3 BPM`) â€” active trailer score (`M_STEAM` in `build_audio_v6.py`)
  - `afterglow_jwoodward.mp3` (`207.5 s`, `99.4 BPM`) â€” warm builds at `107.5 s`, `145.5 s`, `161.0 s`
  - `epic_trailer_soundrider.mp3` (`115.2 s`, `99.4 BPM`) â€” steady cinematic energy
  - `orchestral_beat_cazz.mp3` (`135.4 s`, `92.3 BPM`) â€” orchestral pulse
  - `future_inspiration_soundrider.mp3` (`95.6 s`, `123.0 BPM`) â€” upbeat tech/3D energy
  - `inspire_motivation_soundrider.mp3` (`93.8 s`, `129.2 BPM`) â€” high-energy promo/shorts

### B. SFX Banks
- **Core Episode SFX (`assets/sfx/`):** `impact.wav`, `riser.wav`, `shimmer.wav`, `tap_soft.wav`, `whoosh.wav`, `whoosh_soft.wav`
- **Curated CC0 SFX (`references/sound/sfx/cc0/`):** `bell_dingdong.mp3`, `chime_glimmer.mp3`, `chime_sparkle.mp3`, `cine_boom.mp3`, `clock_tick.mp3`, `ding.mp3`, `glass_tap.mp3`, `marker_stroke.mp3`, `mouse_click.mp3`, `paper_slide.mp3`, `reverse_swell.mp3`, `shutter.mp3`, `stamp_thud.mp3`, `whoosh_soft_a.mp3`, `whoosh_soft_b.mp3`
- **CC0 Freesound Bank (`references/sound/sfx/cc0_bank/`, full attribution & URLs in `manifest.json`):** `paper_tear_{a,b,c}.mp3`, `pen_scratch.mp3`, `marker_squeak.mp3`, `typewriter_{key,short}.mp3`, `shutter_burst.mp3`, `whoosh_{1,air,decc0,logo}.mp3`, `riser_{short,bright,tension_long}.mp3`, `rev_cymbal_{a,b}.mp3`, `hit_{big,cine,title_layered}.mp3`, `braam_timpani.mp3`, `sub_drop_{a,b}.mp3`, `piano_{stinger,transition}.mp3`, `ting_{metal,prog}.mp3`, `projector.mp3`, `pulse_tension.mp3`

---

## 5. Reference Implementations & Skills for AI Audio

1. **This Project's Reference Audio Pipeline:**
   - [`trailer/build_audio_v6.py`](../05_PROJECT_CODE/trailer/build_audio_v6.py) â€” parses Remotion TSX beat timestamps + element `at` frames directly, spots 55 foley cues, shapes Act 1/2/3 music & silence drop, normalizes dialogue, runs 2-pass loudnorm, outputs `audio_report_v6.json`.
   - [`trailer/audio_tools.py`](../05_PROJECT_CODE/trailer/audio_tools.py) â€” reusable NumPy + FFmpeg DSP/loudness helpers (`-threads 2`, RAM-safe).
2. **Global AI Audio Skills (installed across harnesses):**
   - `sound-design` (from `claude-motion`) â€” pure-Python procedural synthesis (`sfx/synth.py`, `sfx/mix.py`, `sfx/loudness.py`) synced to `timeline.json`.
   - `sound-effects` (from `motion-graphics`) â€” beat-grid alignment (`librosa`) + bundled CC0 SFX kit + `-16 LUFS` verification plots.
   - `real-sound` â€” acoustic realism and foley placement rules.
   - `openmontage/skills/creative/sound-design.md` â€” broadcast ducking, voice EQ (`HPF 80Hz`, `-500Hz`, `+2-5kHz`, `-6-8kHz`), and platform LUFS matrix.
   - `cinematic-skill/scripts/build_sfx.py` & `mix_soundtrack.py` â€” procedural cue synthesis + ducked narration mix.

---



| Linked Folder | Source | Contents & Best Use |
|---|---|---|

**Procedural Python SFX Engines (zero sample files needed):**
