import {Easing, interpolate} from 'remotion';
import theme from './theme.json';

// All look-and-feel values come from theme.json. Swap that one file to re-skin the video.
export const FPS: number = theme.fps;
export const WIDTH: number = theme.width;
export const HEIGHT: number = theme.height;
export const C = theme.colors;
export const BRAND: string = theme.brand;
export const FONT_FILE: string | null = theme.fontFile;
/** Family registered by FontGate when fontFile is set. */
export const FONT_FACE = 'ThemeFont';
export const FONT = FONT_FILE ? `'${FONT_FACE}', ${theme.fontFamily}` : theme.fontFamily;

// Text specs per element (px at full size)
export const T = {
  intro: {fontSize: 64, fontWeight: 600, lineHeight: 1.15},
  title: {fontSize: 48, fontWeight: 600, lineHeight: 1.2},
  body: {fontSize: 36, fontWeight: 500, lineHeight: 1.4},
  caption: {fontSize: 36, fontWeight: 500, lineHeight: 1.35},
  label: {fontSize: 28, fontWeight: 500, lineHeight: 1.3},
  tick: {fontSize: 24, fontWeight: 500, lineHeight: 1.25},
} as const;

export const ML = 120; // horizontal margin
export const MT = 88; // top margin

export const EASE = Easing.bezier(0.33, 0, 0.2, 1);
const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

/** 0 to 1 over dur frames starting at start. */
export const prog = (f: number, start: number, dur = 8) =>
  interpolate(f, [start, start + dur], [0, 1], {...clamp, easing: EASE});

/** Eases through [frame, value] keys, dur frames per move. */
export const steps = (f: number, keys: [number, number][], dur = 8) => {
  let v = keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    const [k, target] = keys[i];
    if (f < k) break;
    v = v + (target - v) * prog(f, k, dur);
  }
  return v;
};

export type Rect = {x: number; y: number; w: number; h: number};
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const lerpRect = (a: Rect, b: Rect, t: number): Rect => ({
  x: lerp(a.x, b.x, t),
  y: lerp(a.y, b.y, t),
  w: lerp(a.w, b.w, t),
  h: lerp(a.h, b.h, t),
});
