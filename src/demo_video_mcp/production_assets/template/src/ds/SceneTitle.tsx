import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {BRAND, C} from '../theme';
import {Abs, LOGICAL, Layer, R, fade} from './Stage';

/* Scene card: a small "Scene N" label and up to two title lines on a light surface,
   with a short accent bar. Visible for `duration` frames, fading in and out over 8 frames. */

export const SceneTitle: React.FC<{no: number; lines: [string, string?]; duration: number; label?: string}> = ({no, lines, duration, label = 'Scene'}) => {
  const f = useCurrentFrame();
  const o = fade(f, 0, duration - 8);
  const rise = (1 - fade(f, 2, undefined, 12)) * 6;
  const rows = lines.filter(Boolean) as string[];
  const top = LOGICAL.h / 2 - (rows.length * 36 + 24) / 2;
  return (
    <AbsoluteFill style={{background: C.paper, opacity: o}}>
      <Layer>
        <Abs style={{left: 96, top, width: 4, height: rows.length * 36 + 24, borderRadius: R.xxsmall, background: C.brand}} />
        <div style={{position: 'absolute', left: 116, top, transform: `translateY(${rise}px)`}}>
          <div style={{fontSize: 14, fontWeight: 600, color: C.brand, height: 24}}>
            {label} {no}
          </div>
          {rows.map((t) => (
            <div key={t} style={{fontSize: 28, fontWeight: 600, lineHeight: '36px', color: C.ink}}>
              {t}
            </div>
          ))}
        </div>
        {BRAND ? (
          <Abs style={{left: 96, bottom: 32, fontSize: 12, fontWeight: 500, color: C.inkSub}}>{BRAND}</Abs>
        ) : null}
      </Layer>
    </AbsoluteFill>
  );
};
