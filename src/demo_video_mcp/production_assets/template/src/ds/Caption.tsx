import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {Abs, LOGICAL, Layer, R, fade} from './Stage';

/* Narration caption: light text on a dark pill, at most two lines, at the bottom.
   ProductWindow leaves this strip free so captions never cover the product screen. */

export const Caption: React.FC<{text: string; inAt: number; outAt: number}> = ({text, inAt, outAt}) => {
  const f = useCurrentFrame();
  const o = fade(f, inAt, outAt);
  if (o <= 0) return null;
  return (
    <Layer>
      <Abs style={{left: 48, right: 48, bottom: 16, height: 68, display: 'flex', alignItems: 'center', justifyContent: 'center', opacity: o}}>
        <div
          style={{
            maxWidth: LOGICAL.w - 200,
            textAlign: 'center',
            background: C.ink,
            color: C.text,
            fontSize: 18,
            fontWeight: 500,
            lineHeight: 1.35,
            padding: '8px 16px',
            borderRadius: R.large,
            wordBreak: 'keep-all',
            textWrap: 'balance',
          }}
        >
          {text}
        </div>
      </Abs>
    </Layer>
  );
};
