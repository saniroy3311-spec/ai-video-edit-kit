# styles/ — presets

Each JSON is a partial override of `config/house_style.json`. Apply by merging into the
project's `"style": {}` in `project.json` (or copy the keys). Keys starting with `_` are notes.

| Preset | Use for |
|---|---|
| `vox-documentary.json` | Evidence-driven explainers (Vox look) |
| `shorts-punchy.json` | Vertical 9:16 Shorts/Reels/TikTok |
| `clean-talking-head.json` | Calm 16:9 YouTube / interview polish |

Approved Mode 2 styles are saved here as `<name>.json`; loved ones are also copied to
`memory/style_library/`. Font and grade names must exist in FilmCraft/`assets/fonts` — verify
with a `--preview` render before relying on a new preset.
