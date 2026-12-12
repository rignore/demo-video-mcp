import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, Rect} from '../theme';
import {R, fade} from './Stage';
import {toWindow, useCamera} from './ProductWindow';

/* Outline around a key area. Put it inside ProductWindow; rect is in product (1920x1080) coordinates.
   It follows the camera when the window zooms. Border only, no fill. */

export const Highlight: React.FC<{rect: Rect; inAt: number; outAt?: number; pad?: number}> = ({rect, inAt, outAt, pad = 6}) => {
  const f = useCurrentFrame();
  const cam = useCamera();
  const o = fade(f, inAt, outAt, 10);
  if (o <= 0) return null;
  return (
    <div
      style={{
        position: 'absolute',
        ...toWindow(cam, {x: rect.x - pad, y: rect.y - pad, w: rect.w + pad * 2, h: rect.h + pad * 2}),
        border: `3px solid ${C.brand}`,
        borderRadius: R.medium,
        opacity: o,
      }}
    />
  );
};
