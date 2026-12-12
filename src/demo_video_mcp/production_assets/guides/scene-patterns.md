# Scene patterns

Parts live in `src/ds` of the production template. Colours, fonts, and frame
rate come from `src/theme.json`; do not hardcode them in scenes.

## Parts

| Part | Use |
|---|---|
| `Stage` | Scene background and safe margins |
| `SceneTitle` | One-line conclusion of the scene |
| `ProductWindow` | Recorded or drawn product screen inside a window frame, with zoom |
| `PhoneFrame` | Mobile screen inside a phone frame |
| `Highlight` | Box or dim-around emphasis on one region |
| `Cover` | Opening and ending card |
| `Line` | One narration sentence: audio and caption together |
| `Voice` | Audio only, when the caption is drawn elsewhere |
| `makeCue` | Find a frame by a phrase when word timings exist |

## Timing

- Place each sentence with `Line` by its id. The caption appears a few frames
  before speech and stays half a second after it ends.
- Scene length comes from audio length. `src/narration.json` holds the
  measured seconds per sentence and is generated; do not edit it by hand.
- Before synthesis, `Line` falls back to an estimated duration from the text
  length. Use this for the silent cut.
- Do not write frame numbers that depend on narration. Derive them from the
  previous sentence's end. Hand-written frame constants had to be re-tuned on
  every wording change in a past project.

## Showing a product screen

- Show the screen whole first, then zoom to the region the sentence is about.
  One zoom per sentence at most.
- Highlight one region at a time. Dim the rest instead of adding colours.
- Keep recorded footage and drawn UI visually distinct from real production
  data. If the screen is a design example, say so once on screen.
- Lower sound effects under narration. An alert sound at full level masked
  speech in a past project; 30% worked.

## Reading time for on-screen text

For text the viewer must read without narration: characters × 0.11 s, with a
minimum of 2.5 s. Minimum font size 22 px at 1080p.

## Motion and colour

- No shake or bounce. Use short fades and position eases.
- Colour ratio about 6:3:1 for background, surface, and emphasis.
- Keep the same layout frame across scenes: title position, card area, and
  caption line stay where they are.
- Reuse one diagram and add to it step by step instead of drawing a new one
  for each sentence.

## Checks while building

- Type check before every render.
- Look at stills taken from the middle of sentences. A still taken during a
  transition shows overlap that is not a layout problem.
