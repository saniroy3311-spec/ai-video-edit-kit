# Style library

Pick a look in Stage 7 (`docs/PROCESS.md`) by matching the **video type**, the **person** and the **brand**.
Each style lists what defines it, when to use it, and the skills that build it. Brand colours, fonts and caption
rules always come from `brands/<brand>/brand.json` - a style is the motion grammar, the brand is the paint.

| # | Style | Best for | Skills |
|---|---|---|---|
| 1 | [Editorial explainer](#editorial-explainer) | talking heads, tips, opinion | `ghost-editor`, `remotion-best-practices` |
| 2 | [Vox collage / scrapbook](#vox-collage--scrapbook) | stories, history, "why" explainers | `vox-director`, `vox-explainer` |
| 3 | [Podcast trailer](#podcast-trailer) | episode teasers, launches | `video-edit`, `sound-effects`, `music` |
| 4 | [Podcast clip Shorts](#podcast-clip-shorts) | 9:16 clips from long conversations | `claude-shorts` |
| 5 | [Motion graphics / product promo](#motion-graphics--product-promo) | SaaS, apps, launches | `bang-motion`, `remotion-best-practices` |
| 6 | [UGC hook](#ugc-hook) | ads, phone-first social | `ghost-editor` |
| 7 | [Kids educational animation](#kids-educational-animation) | learning content for children | `anatomy`, `remotion-best-practices` |
| 8 | [3D cinematic](#3d-cinematic) | openers, product reveals, worlds | `threejs-*`, `gsap-*`, `sculta` |

Ready-made numeric presets (caption sizes, cut rates, loudness): `styles/05_ai_video_edit_styles/06_Studio_Style_Presets/`.

---

## Editorial explainer
- **Look:** clean frame, one person, soft grade; bold two-line captions with one highlighted word; small labelled cards that slide in on the listener's side.
- **Motion:** cards land on the spoken word (+-150 ms); gentle 3-5 % push-ins; hard cuts only on a layout change.
- **Sound:** voice first; soft whoosh / tap under cards (>= 12 dB under words); light bed or none.
- **Use when:** the person is the message. **Avoid when:** the subject needs lots of pictures.

## Vox collage / scrapbook
- **Look:** paper textures, torn edges, cut-out photos, tape, stamps, maps and documents, highlighter strokes.
- **Motion:** one camera drifting over a designed board; elements pop on the narrator's word; parallax layers.
- **Sound:** paper slides, stamp thuds, marker strokes; investigative 100-110 BPM pulse.
- **Use when:** a story with places, dates, numbers or archive images. Text is built in code (never baked into AI images).

## Podcast trailer
- **Look:** cold open on the strongest line, then quote cards, guest name supers, fast picture changes.
- **Motion:** cuts on beats; build to a riser; end on a title + date card.
- **Sound:** music drives; voice ducks the bed; one impact at the title.
- **Structure:** hook (3-5 s) -> 3-5 best moments in story order -> promise -> title. 45-90 s.

## Podcast clip Shorts
- **Look:** 9:16, speaker large (split screen for two people), captions in the safe zone, a one-line title at top.
- **Motion:** punch-ins every 4-8 s; layout change at every same-speaker cut.
- **Rules:** start on the first spoken word of a strong line; the clip must make sense alone; clean ending, no "welcome".

## Motion graphics / product promo
- **Look:** UI mockups, device frames, kinetic typography, brand colour blocks.
- **Motion:** eased, physical, continuous (one hero element travelling through the product); no slide-deck cuts.
- **Sound:** clicks and whooshes synced to UI events; upbeat bed.

## UGC hook
- **Look:** phone-shot, close, authentic; laptop/phone screen inserts; big hook text in the first second.
- **Motion:** fast first 3 s, then calm; screen inserts slide over the face only when the face is not talking.

## Kids educational animation
- **Look:** bright, flat, rounded shapes; big readable words; one idea per screen.
- **Rules:** slow pace, repeat the key word, no scary sounds, first names only, never show a child's personal details.

## 3D cinematic
- **Look:** a low-poly or stylised 3D world, real lighting, depth of field.
- **Motion:** one continuous camera path (GSAP timeline); objects react as the camera passes.
- **Models:** generate props with `sculta` (headless 3D modeling, Blender alternative) and export `.glb`.

---

**Copying a reference video:** use `video-understand` to break it down (shot list, timing, caption style,
colours, sound), write the result as a new section here, then build it. Keep the reference clip itself out of git.
