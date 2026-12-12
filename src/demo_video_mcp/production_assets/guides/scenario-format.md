# Scenario format

One Markdown file holds the message design, every scene's narration and
screen direction, and the version record.

## Header

Date, source document, target length, estimated length, and status (draft or
approved). Record the voice and version only in the final section, so that the
header never contradicts the result.

## Scene block

```markdown
## Scene 2. Finding the cause (0:26–1:20)

**Narration**
- 2-1: To narrow down the cause, you need to know what happened just before.
- 2-2: The trend since the restart shows that moment.

**Screen**
- Title: one line stating the scene's conclusion
- Stage: product window with the trend view; highlight the restart marker
  when 2-2 starts
- Footage: recording job artifact or "drawn in code"
```

- The server reads this block. A scene is a `##` heading that contains a
  `**Narration**` (or `**내레이션**`) block, and each narration line is
  `- id: sentence`. Write the target as `Target length: 3:00` (or
  `목표 길이: 3:00`) in the header. Other blocks are for people and are not
  parsed.
- Save the file as `scenario.md` in the project folder and run
  `validate_production_scenario` after every wording change. It writes
  `src/script.json`, which the scenes read, so captions never drift from the
  scenario.
- Give every sentence a stable id (`scene-number`). Audio files, caption
  entries, and resynthesis all refer to this id. Split a long sentence into
  `2-1a`, `2-1b` instead of renumbering.
- State when each stage element appears by sentence id, never by frame number.
- Three to five stage elements per scene. One emphasis colour, on the thing
  being talked about now.
- Prefer diagrams without numeric scales. Show at most one figure per scene,
  and only when its source exists.

## Review

- Show one scene at a time. Do not present a long scenario in one block.
- Separate comments that change facts from comments that change wording.
  When a fact changes, check the source document for the same statement.

## Final section

After rendering, append: versions and their lengths, the voice and model
used, where the result differs from the scenario, words whose pronunciation
needed attention, and spliced points with timestamps.
