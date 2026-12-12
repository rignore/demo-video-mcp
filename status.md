# Project Status

## Production stage extension (phases 1 to 3 built, dry run done, 2026-12-12)

The server is taking over the steps after recording: narration script,
voice synthesis, editing, pre-delivery checks and render. Design:
`docs/PRODUCTION_DESIGN.md`.

Built:

- Ten tools: `import_production_footage` (`footage.py`); `get_production_runtime_status`, `create_production_project`,
  `check_production` (`production.py`); `validate_production_scenario`,
  `synthesize_narration`, `split_narration`, `patch_narration`
  (`narration.py`); `render_production`, `get_production_render`
  (`render.py`).
- Guides and the Remotion template are inside the package
  (`src/demo_video_mcp/production_assets/`) and listed in `pyproject.toml`.
- The template renders any validated scenario as a silent cut without scene
  code (`src/scenes/Draft.tsx`); scenes read narration from the generated
  `src/script.json`.
- Imported recordings are registered in the generated `src/clips.json`
  with the recording job's step ids as named marks.
- Tests: `tests/test_production.py` 12, `tests/test_narration.py` 15,
  `tests/test_footage.py` 4.

Verified on 2026-12-12:

- Narration check on a real 4 min 41 s video with its 31-sentence script in
  order: match 0.975; it reported the one word that had been patched in the
  earlier version of that video, one particle the recogniser hears
  differently, the one sentence missing from the script file, and a trailing
  recogniser artifact flagged as such.
- End to end through tool calls in one process: project, scenario
  validation, silent cut (48.9 s), system voice for nine sentences, narrated
  render (55.6 s), checks (narration 1.0, loudness -16.5 LUFS, no black
  frames). The caption sheet was read by eye.

- Footage: a stand-in recording job (generated test video, two step
  marks) was imported, played in a scene through `ProductWindow`, zoomed
  at a mark, rendered and checked. Stills were read by eye.

- Phase 4 dry run with a made-up subject (a room booking page written for
  the test), every step through MCP stdio calls to a freshly started
  server: runtime status, guide read, project creation, a real browser
  recording job of the page (two click steps approved), footage import with
  four step marks, scenario validation, `npm install` in the new project,
  silent cut (47.3 s), system voice for eight sentences, narrated render
  (54.6 s), checks (narration 1.0, loudness -16.4 LUFS, no black frames).
  One scene used the recording with each stretch between marks fitted to
  its narration line; the other two were default draft scenes.
- A built wheel contains the guides and the template (37 files).

Not verified:

- A real video with a real subject, reviewed by a person. The dry run
  proves the procedure, not the quality of the result: two of its three
  scenes were placeholders and the voice was the system voice.
- The tools called from the owner's MCP client (Claude Code or Codex). The
  dry run used a script speaking the protocol; the client's running server
  still has the old code until it is restarted.
- The system voice on anything but macOS (it is macOS only by design).

Remaining plan:

1. Owner restarts the MCP server in the client.
2. Make the next real video with this server only. Retire the separate
   agent skill after that video is accepted, not before.
3. Later, if wanted: a paid voice provider as a plugin. Today paid voices
   are synthesized outside the server and registered with `split_narration`.

Found in the dry run and fixed: scene headings such as "Scene 2. Title"
were shown with the number twice; the number is now stripped when the
scenario is read.

Open, owner decision:

- A product-specific plugin folder and product name already exist in this
  public repository (plugins, README, docs, two tests). Not changed. Whether
  to move it out of the repository is undecided.

Rule: no organisation or product specific content in core, guides, templates
or docs. Themes, voices and case notes stay in plugins or outside the
repository.

## Completed

- Caption-aware recording flow
  - Decide caption necessity from the full user flow during planning.
  - Include each screen and its exact caption text in preflight for user review.
  - Bind approved captions to the frozen plan hash.
  - Generate timed WebVTT and burned-in Full HD MP4 artifacts for web and
    Android recordings.

## Verification

- `python -m unittest discover -s tests -p 'test_*.py' -v` — 59 passed
- Web and Android integration tests produced `captions.vtt` and
  `video-captioned.mp4`.

## Completed

- GitHub publish
  - Pushed the caption workflow, contributor guide, and native runtime fix to
    `codex/publish-demo-video-mcp`.
  - Opened draft PR #2 against `main`.
  - Excluded generated MP4 and manifest artifacts.
