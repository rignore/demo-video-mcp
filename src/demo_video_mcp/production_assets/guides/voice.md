# Voice

## Rule: synthesize once, at the end

Fix the script and timing with the silent cut first. Every wording change
after synthesis costs paid usage and a re-check.

## Choosing a voice

Synthesize the same two or three sentences with each candidate voice,
including one sentence with an abbreviation or a number. Let the user listen
and choose. Record the chosen voice and model in the scenario's final section.

## Before paid synthesis

Tell the user:

- characters to synthesize and the provider's unit price or credits,
- the estimate **with a margin of at least 20%** (an estimate of 700 credits
  became 858 in a past project),
- remaining quota.

Synthesize only after an explicit yes. Never pass an API key as a tool
argument or write it to a file.

## Sentence-level audio

Synthesize per scene for natural flow, then split at pauses into one file per
sentence id. This makes two things possible:

- placing each sentence exactly where its screen change happens,
- fixing one sentence without touching the rest.

Normalize loudness when splitting and record each sentence's length.

## Pronunciation

- Spell abbreviations the way they should be read when the model misreads
  them (for example "A P I").
- After synthesis, run the narration check. A written difference such as a
  spelled-out number is not an error; listen before deciding.

## Fixing one word

Try in this order. Each step needs the user's approval when it costs usage.

1. **Splice from another sentence.** If the same word is pronounced correctly
   elsewhere, cut it and join at a silent gap. No cost.
2. **Resynthesize the one sentence.** A new take can fix the target word and
   blur another. Compare both takes with the narration check.
3. **Join two takes.** Use the good part of each, cutting inside a silent gap
   between words.

Keep the original files. After any splice, transcribe at normal and reduced
speed, and list the timestamp for the user to listen to. A transcript match
does not prove the join sounds natural.
