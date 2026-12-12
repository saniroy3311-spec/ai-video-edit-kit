# Lessons (kit-wide)

Add a line at the top of the right section after every project: **what went wrong -> the rule now.**
The detailed round-by-round history from real client work is kept privately.

## Editing
- ASR word times are 0.3-0.6 s off and ASR misses false starts -> cut edges come from the measured audio, never from word times alone.
- Prompted ASR invents repeats -> judge with un-prompted ASR + frames + ears.
- An automatic silence trimmer that trusts ASR deletes words ASR never heard -> every trim is checked against the envelope.
- A client never wants the talking person hidden -> never write a QA exception for your own design choice.
- A cut right after a question, without its answer, always gets flagged by the client.

## Machine (8 GB laptops)
- One heavy job at a time; run it through `tools/safe.ps1`; never decode raw 4K in Remotion; no Whisper medium/large next to a render.
- Long encodes run detached and in chunks; a killed job keeps the finished chunks.
- A looped still enters ffmpeg at 25 fps: give stills `-framerate 30` and assert each chunk's frame count.
- Keep `.ps1` files ASCII (PowerShell 5.1 reads BOM-less files as ANSI).
- Copy media to flaky USB drives with a verifying copier, never Explorer moves.

## Delivery
- Stop at "READY FOR REVIEW" before the final render; render only after the OK.
- Final MP4: -14 +-0.5 LUFS, TP <= -1 dBTP, blackdetect clean (`tools/qa_final.py`).
