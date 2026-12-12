# The process: from a new raw video to delivered films

Every new video goes through the same stages. **Understand first, edit second.** Nothing is cut before the
whole video has been turned into text and data, read end to end, and the plan has been approved.

Three user approvals are mandatory: the **edit plan** (Stage 6), the **look** (Stage 8), and the **review build** (Stage 10).

---

## Stage 0 - Set up the project (2 min)

```
python tools/new_project.py <name> --video <raw file> [--mic HOST=host.wav --mic GUEST=guest.wav] \
       --brand <brand folder> --type podcast|talking_head|interview|... [--lang en|hi|bn|auto]
```
- The raw file is never edited. `project.json` points at it.
- New brand? Copy `brands/_template/` to `brands/<brand>/` and fill in `brand.json`, logo and fonts first (see `docs/BRANDS.md`).
- Check the machine: `python tools/doctor.py`. Check no other render is running (8 GB machines: one heavy job at a time).

## Stage 1 - Turn the video into text and data (automatic)

```
python understand/understand.py --project <name>          # or via tools/safe.ps1 on an 8 GB laptop
```
Outputs in `projects/<name>/analysis/`:

| File | What it is |
|---|---|
| `transcript.txt` | the whole video as a script, `[mm:ss] SPEAKER: text` (un-prompted ASR) |
| `words.json` | every word with time, speaker, confidence |
| `sound.json` | speech level, noise floor, SNR per mic; dropouts, clipping, bumps, overlap talk |
| `pauses.json` | every gap measured on the audio, each speaker's natural rhythm, suggested length per long pause |
| `takes.json` | fillers, stutters, repeated phrases / false starts, retake cues, unclear words, dead air, questions |
| `face.json` | faces, look-away, eyes closed, yawn, blur, dark, big movement, shot changes |
| `issues.json` | all problems merged, with severity and a suggestion |
| `report.html` | open in a browser: timeline + problem list + transcript + video |
| `contact_sheet.jpg` | thumbnails across the whole video |

Takes about 1-2x the video length on a laptop CPU (`--beam 1` is ~2x faster). Resumable.

## Stage 2 - Read and understand the whole video (editor = Claude)

Read `transcript.txt` from start to end like a script, with `contact_sheet.jpg` and `summary.json`. Write
`plan/story_map.md`:
- **What the video is about** in 2 lines, and who it is for (from `brand.json` audience).
- **Chapters / topics** with times.
- **MUST-KEEP moments**: the main points, stories, emotional lines, funny lines, names, numbers, the call to action.
- **Question -> answer pairs** (`takes.json` questions). A question always keeps its answer.
- **Best lines** for the hook, the trailer and the Shorts (Stage 7 uses them).
If the user sent research or a reference video for this type of content, read it here
(`references/STYLES.md`, skill `video-understand`).

## Stage 3 - Review the problems (editor)

Go through `issues.json` / `report.html` by severity. For each item, look at the frames and listen:

| Kind | Typical decision |
|---|---|
| retake cue, repeated phrase, false start | keep the good take, cut the bad one (usually the first) |
| dropout (hole in the recording) | cut the hole, never the word next to it |
| clipping, bump / pop | repair (de-click, duck 30 ms, other mic) or cut if it is in a pause |
| filler (um, uh) | cut only when both edges are silent; keep a thinking beat the viewer needs |
| dead air, setup chat, technical break | cut |
| eyes closed, yawn, blurry, out of frame | cut, or cover with b-roll / a card / the other camera |
| looking away, big movement | usually keep (listening, natural); cut only if it reads as distracted |
| unclear speech | listen; fix the caption or cut if it can't be understood |

Prompted ASR invents repeats: judge by the un-prompted transcript **plus** the picture and your ears.

## Stage 4 - Decide what to cut and what not to cut (editor)

Rules:
- **Never cut**: a MUST-KEEP moment, an answer without its question, half a sentence, the start of a thought.
- **A cut right after a question fails** unless the answer is kept.
- **Gaps**: shorten long pauses to the speaker's own rhythm (`pauses.json` `suggest_keep`: 0.30-0.60 s within a
  speaker, 0.35-0.80 s at a turn, never below 0.25 s). Keep a longer beat before an important line and after a
  joke or an emotional line. A long pause *is* sometimes the moment - keep it.
- **Every cut edge sits inside a measured quiet run** (`q0..q1` in `pauses.json`), with >= 40 ms before a word
  starts and >= 60 ms after a word ends. Never place a cut from ASR word times alone (they can be 0.3-0.6 s off).
- **Same person on both sides of a cut** = needs a layout or camera change, or no cut (a jump cut reads as an error).

Write `plan/edit_decisions.json`:
```json
{"keep": [{"src_in": 3.42, "src_out": 61.88, "speaker": "HOST", "why": "intro + question 1"}],
 "cuts": [{"src_in": 61.88, "src_out": 64.10, "words": "so so what I", "why": "false start"}],
 "gate_exceptions": []}
```
Then run the gate: `python tools/cut_gate.py --project <name>` -> must PASS (FAIL = move the edge to a quiet dip
or clear it by ear and list it in `gate_exceptions`).

## Stage 5 - Decide the screen for every moment (editor)

`plan/screen_plan.json`: for each stretch, the layout - single speaker / split / wide / card / b-roll / photo.
- The person who is talking is **always visible** (never cover the talker with a card).
- Change layout at a same-person cut; change picture every 6-10 s (12-20 s on emotional lines) unless the brand says otherwise.
- Cards land on the spoken word (+-150 ms) and sit on the listener's side.
- Captions stay out of faces and out of the platform UI zones (9:16).

## Stage 6 - The plan for the user's OK  (APPROVAL 1)

Show the user, in plain words:
- the exact words that will be **KEPT** and **CUT** (from `edit_decisions.json`),
- the problems found and what you will do with each,
- the new length.
Wait for the OK. Change only what they ask.

## Stage 7 - Creative plan (editor)

`plan/creative_plan.md`, all from the same understanding:
- **Intro**: the strongest hook line (cold open, no logo/music if the brand says so), then the title.
- **Animation style**: pick from `references/STYLES.md` to suit the topic, the person and the brand
  (Vox collage, editorial cards, clean minimal, 3D, explainer...). Skills: `vox-director`, `vox-explainer`,
  `remotion-best-practices`, `bang-motion`, `anatomy`, `threejs-*`, `sculta` (3D models).
- **Captions**: style from `brand.json` captions.
- **Music + SFX**: bed -20 dB under speech, SFX >= 12 dB under words (`references/sound/SOUND_DESIGN_GUIDE.md`).
- **Trailer**: 5-8 strongest moments in story order, 45-90 s (`references/STYLES.md` (podcast trailer)).
- **Shorts**: 5-10 stretches that make sense alone, strong first line, clean end, 20-60 s
  (skill `claude-shorts`).

## Stage 8 - Look samples  (APPROVAL 2)

Before building everything, show 2-3 style samples or a 10-20 s demo with voice. Build the rest only after the OK.

## Stage 9 - Picture and sound

- Picture: colour, white balance, sharpen, face clarity; framing per `screen_plan.json`.
- Sound: voice chain (no gate), denoise only if `sound.json` says noisy (`ffmpeg -af arnndn=m=models/denoise/cb.rnnn`),
  music + SFX mix.

## Stage 10 - Build and review  (APPROVAL 3)

Build the project (Remotion / HyperFrames / OpenFilm engine), run the automatic checks (faces never covered,
captions spelled right), then **stop** and write `READY FOR REVIEW`. The user looks first.

## Stage 11 - Render (after the OK)

Long renders run detached, in chunks, through `tools/safe.ps1` (RAM gate, 2 threads). No pop-up windows.

## Stage 12 - Final QA  (FAIL blocks delivery)

```
python tools/qa_final.py final/<film>.mp4 [--allow-black 12.0-13.5]
```
Loudness -14 +-0.5 LUFS, true peak <= -1 dBTP, no stray black, no freeze. Plus: the final transcript matches the
plan (re-run Stage 1 on the export and diff the text), captions spell-checked, contact sheet looked at.

## Stage 13 - Deliver

`projects/<name>/final/`: MP4(s), `.srt`, chapters, a short summary of what changed and what QA said.

## Stage 14 - Client changes

Echo the exact words to keep and cut, change only those, and prove nothing else moved (transcript diff +
frames outside the changed windows match the previous version).

## Stage 15 - Notes

Write what changed and any new mistake into `docs/LESSONS.md` (the kit's lessons file), so the next video starts smarter.
