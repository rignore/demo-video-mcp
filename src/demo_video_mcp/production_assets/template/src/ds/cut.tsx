import React from 'react';
import {OffthreadVideo, Sequence} from 'remotion';
import {FPS} from '../theme';

/* Edit table that shortens waiting time in a recording.
   cut([[fromSec, toSec, rate], ...]) lists the ranges to keep and their speed; gaps are dropped.
   - len: length after cutting (frames)
   - at(sec): frame in the cut video for a time in the recording. Use it for every zoom, highlight and caption time.
   Pass cut={table} to ProductWindow / PhoneFrame instead of from. */

export type Seg = [from: number, to: number, rate: number];
export type Cut = {segs: {from: number; rate: number; start: number; len: number}[]; len: number; at: (sec: number) => number};

export const cut = (list: Seg[]): Cut => {
  let start = 0;
  const segs = list.map(([from, to, rate], i) => {
    if (to <= from || rate <= 0 || (i > 0 && from < list[i - 1][1])) throw new Error(`Invalid cut range: ${from}-${to}`);
    const s = {from, rate, start, len: Math.round(((to - from) * FPS) / rate)};
    start += s.len;
    return s;
  });
  const len = start;
  const at = (sec: number) => {
    for (const s of segs) {
      if (sec <= s.from) return s.start;
      const f = s.start + Math.round(((sec - s.from) * FPS) / s.rate);
      if (f < s.start + s.len) return f;
    }
    return len;
  };
  return {segs, len, at};
};

/** Video that follows the cut table. The last range stays open so it keeps playing under a following clip. */
export const ClipVideo: React.FC<{src: string; cut?: Cut; startFrom?: number; style: React.CSSProperties}> = ({src, cut: c, startFrom = 0, style}) => {
  if (!c) return <OffthreadVideo src={src} startFrom={startFrom} muted style={style} />;
  return (
    <>
      {c.segs.map((s, i) => (
        <Sequence key={s.from} from={s.start} durationInFrames={i === c.segs.length - 1 ? undefined : s.len} layout="none">
          <OffthreadVideo src={src} startFrom={Math.round(s.from * FPS)} playbackRate={s.rate} muted style={style} />
        </Sequence>
      ))}
    </>
  );
};
