import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, FONT, HEIGHT, WIDTH, prog} from '../theme';
import {FontGate} from './FontGate';

/* Base of every composition.
   Graphics are laid out on a 960-wide logical canvas that Layer scales up to the video size. */

export const LOGICAL = {w: 960, h: (960 * HEIGHT) / WIDTH, scale: WIDTH / 960};

/** Shared radii and shadow (logical px). */
export const R = {xxsmall: 2, small: 4, medium: 6, large: 8, xlarge: 16} as const;
export const SHADOW = '0 8px 24px rgba(15, 23, 42, 0.18)';

type Surface = 'default' | 'light';
export const surfaceColor = (s: Surface) => (s === 'light' ? C.paper : C.bg);

/** Composition root: sets the font, waits for it, paints the background. */
export const Stage: React.FC<{surface?: Surface; children: React.ReactNode}> = ({surface = 'default', children}) => (
  <FontGate>
    <AbsoluteFill style={{background: surfaceColor(surface), fontFamily: FONT}}>{children}</AbsoluteFill>
  </FontGate>
);

/** 960-wide logical layer scaled to the video size. */
export const Layer: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <div
    style={{
      position: 'absolute',
      left: 0,
      top: 0,
      width: LOGICAL.w,
      height: LOGICAL.h,
      transform: `scale(${LOGICAL.scale})`,
      transformOrigin: '0 0',
      fontFamily: FONT,
      ...style,
    }}
  >
    {children}
  </div>
);

export const Abs: React.FC<{style?: React.CSSProperties; children?: React.ReactNode}> = ({style, children}) => (
  <div style={{position: 'absolute', ...style}}>{children}</div>
);

/** Opacity 0 to 1 at inAt, back to 0 from outAt (optional). Default transition is 8 frames. */
export const fade = (f: number, inAt: number, outAt?: number, dur = 8) =>
  prog(f, inAt, dur) * (outAt === undefined ? 1 : 1 - prog(f, outAt, dur));
