# Adapting the kit to a new brand

1. `cp -r brands/_template brands/<brand>` (Windows: copy the folder in Explorer).
2. Fill in `brands/<brand>/brand.json`:
   - **colors / fonts / logo**: from the brand's website or guidelines. Put the font files (`.ttf`, with their
     licence `.txt`) in `brands/<brand>/fonts/` and the logo (transparent PNG) next to `brand.json`.
   - **captions / cards / intro / outro**: how text looks and moves. Start from the closest style in
     `references/STYLES.md`.
   - **music**: where music may come from, and how loud under speech.
   - **editorial_rules**: anything the brand must never show or say (privacy, claims, credentials, disclosures).
   - **export**: resolution, loudness, Shorts rules.
3. Optional: a colour grade as a HaldCLUT PNG (`grade.hald_clut`), applied with ffmpeg `haldclut`.
4. Start projects with `--brand <brand>`.

No engine hard-codes a brand: they read `brand.json`. `brands/example/` is a complete demo (a made-up brand).

Tip: if all you have is the brand's website, Claude can read it and fill `brand.json` for you
(colours from the CSS, fonts from the page, voice from the copy) - then check it with the client.
