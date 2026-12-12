# Pre-delivery checks

Run `check_production` on the rendered MP4. Pass the narration as `script`
(list of sentences in order) or `script_path`.

## Reading the results

| Check | What it measures | How to read it |
|---|---|---|
| `narration` | Transcript against the script | Each difference has a sentence and a time. Numbers and abbreviations often differ only in writing. Listen before resynthesizing. `skipped` means no speech-to-text tool: a person must listen to everything |
| `loudness` | Integrated loudness and true peak | Default target −16 LUFS ± 2, peak ≤ −1 dBTP. A video at −19 LUFS sounds quiet next to others |
| `black_frames` | Black intervals of 0.4 s or more | Intended fades and dark cards appear too. Compare each interval with the plan |
| `duration` | Video against audio and against the plan | A gap above 0.5 s between streams usually means audio runs past the last scene |
| `caption_sheet` | Stills from the middle of sentences | Open the sheet. Look for clipped text, caption over content, and captions that do not match the screen |

`unscripted_speech` lists speech not in the script. Speech recognizers invent
phrases over silence, typically a closing "thank you". Items marked
`likely_recognizer_artifact` were far below the programme level. Confirm by
ear when unsure.

## What the checks cannot tell

- Intonation, pace, and whether a splice sounds natural.
- Whether the narration states value or reads the screen.
- Whether shown content is allowed to be public.

## Report to the user

State each check with its number and what it means, then list:

- timestamps a person must listen to (differences, splices),
- checks that were skipped and why,
- anything not verified.

Do not describe a skipped check as passed.
