# Production guides

Read these with `read_video_guide` before writing narration or scenes. They
describe the steps after recording: message design, narration, scenes, voice,
checks, and the case note written when a video is finished.

| Guide | Read it when |
|---|---|
| `message-design.md` | Before any script exists |
| `narration-writing.md` | Writing or revising narration |
| `scenario-format.md` | Turning the design into scenes |
| `scene-patterns.md` | Writing scene code in the template |
| `voice.md` | Choosing a voice, synthesizing, patching |
| `qa-checklist.md` | Reading `check_production` results |
| `case-card.md` | After delivery |

## Order of work and approval points

1. Brief: purpose, audience, key messages.
2. Message design, one page. **User approval.**
3. Scenario. Propose the first 30 seconds, get approval, then write the rest.
   **User approval.**
4. Footage: record product screens with a recording job when the video shows
   a product. Skip for diagram-only videos.
5. Silent cut: scenes and captions only, with estimated reading time.
   **User approval of structure and timing.**
6. Voice synthesis, once, after the script is final. **User approval of the
   estimated usage when the provider is paid.**
7. Place audio and captions sentence by sentence.
8. Run `check_production` and report every result.
9. Render and deliver. Tell the user which timestamps a person must listen to.

Do not move past an approval point without the user's explicit answer.

## Tools for each step

| Step | Tool |
|---|---|
| 3 | `create_production_project`, then write `scenario.md` and run `validate_production_scenario` |
| 4 | Recording job tools, then `import_production_footage`. Scenes refer to moments in the clip by mark name (the recording's step ids). |
| 5 | `render_production`, `get_production_render`. Unbuilt scenes render as a title with captions, so the silent cut covers the whole scenario from the start. |
| 6 | `synthesize_narration` for the free system voice, or `split_narration` to register audio made with another tool |
| 8 | `check_production`; `patch_narration` to fix one sentence |

Voices that cost money are synthesized outside this server. Before that, tell
the user the character count from `validate_production_scenario` and the
price with a margin, and wait for approval.
