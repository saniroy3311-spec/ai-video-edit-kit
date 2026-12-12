# Style 03: Motion Graphics & SaaS Product Promo

**Primary Skills:** `motion-graphics`, `product-launch-video`, `hyperframes-animation`, `bang-motion`, `threejs-*` (for 3D WebGL/WebGPU scenes)
**Detailed Reference Analysis:** [`reports/style_profile_ad06.md`](reports/style_profile_ad06.md)

## Reference Files (`refs/`)
- `01_ad06_networking_at_scale_mg_27s_480x864.mp4` — Pure motion-graphics SaaS ad (27.0s, 30fps: dark emerald-glow problem -> blur flash -> light payoff, glass cards, node graph, mono HUD, 112.5 BPM).
- `02_interview_surge_do_the_math_9x16_45s.mp4` — Hybrid street talking-head + heavy HUD motion graphics (110 Floors counter, 500+ applicant plunge, 1-in-10 grid, live typewriter outreach card, halo CTA).

## Visual & Motion Rules
- **Scene Rhythm:** 4-5s average scene in pure MG, with an internal micro-animation every `0.5-1.5s`. Never leave a static slide for `>2s`.
- **Transitions:** Blur dissolves (`0.4s`), camera/object wipes, or dark-to-light payoff switch on the solution reveal.
- **UI & 3D Rule:** Rebuilt interactive UI components (cursor click -> camera push -> live typing), never flat screenshots. For 3D objects/exploded phones/routes/particles, use `threejs-fundamentals` + `threejs-animation` + `threejs-postprocessing` (targeting `three@0.186` + `THREE.Timer` + `WebGPURenderer` / `WebGLRenderer`).

## Sound Rules (for AI Learning)
- **Music Leads:** Pick a 108-136 BPM track (median 123 BPM; AD 06 = 112.5 BPM) and snap cuts/reveals to bar lines or half-beats. Open strong within `0.15s` (no silent cold open).
- **SFX Accents:** 1-2 deliberate UI ticks/pops per second during builds; whoosh peaking on cuts (`0.2-0.6s`); **riser -> 0.1-0.5s stop-down -> sub impact** once or twice on the main logo/product reveal.
- **Audio Reference Stem:** [`../../03_SOUND_AND_SFX_LIBRARY/sound_references/ref_ad06_motion_graphics_48k.wav`](../../03_SOUND_AND_SFX_LIBRARY/sound_references/ref_ad06_motion_graphics_48k.wav)
