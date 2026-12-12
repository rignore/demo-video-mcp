import React from 'react';
import {Html5Audio, Sequence, staticFile} from 'remotion';
import narrationJson from '../narration.json';
import {FPS} from '../theme';
import {Caption} from './Caption';

/* One narration sentence: voice plus caption.
   id is the sentence key in src/narration.json (generated, do not edit by hand).
   If id is missing there, only the caption shows and its length is estimated from the text,
   so a silent draft can be timed before any audio exists. */

type Entry = {file: string; sec: number};
const narration = narrationJson as Record<string, Entry>;

const LEAD = Math.round(FPS / 6); // caption shows slightly before speech starts
const HOLD = Math.round(0.5 * FPS); // caption stays 0.5s after speech ends
const CHARS_PER_SEC = 7.5;

/** Estimated speech length (sec): non-space characters / 7.5. */
export const estimateSec = (text: string) => text.replace(/\s/g, '').length / CHARS_PER_SEC;

/** Speech length (sec): real audio length if the id is generated, else the estimate. */
export const lineSec = (id: string, text: string) => narration[id]?.sec ?? estimateSec(text);

/** Frames a Line occupies from inAt until its caption is gone. Use it to place the next line. */
export const lineFrames = (id: string, text: string) => LEAD + Math.ceil(lineSec(id, text) * FPS) + HOLD;

export const Voice: React.FC<{id: string; at: number}> = ({id, at}) => {
  const e = narration[id];
  if (!e) return null;
  return (
    <Sequence from={at} layout="none">
      <Html5Audio src={staticFile(e.file)} />
    </Sequence>
  );
};

export const Line: React.FC<{id: string; text: string; inAt: number; outAt?: number}> = ({id, text, inAt, outAt = Infinity}) => (
  <>
    <Voice id={id} at={inAt + LEAD} />
    <Caption text={text} inAt={inAt} outAt={Math.min(outAt, inAt + lineFrames(id, text))} />
  </>
);
