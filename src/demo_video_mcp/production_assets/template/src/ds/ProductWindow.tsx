import React, {createContext, useContext} from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame} from 'remotion';
import {C, FPS, HEIGHT, Rect, WIDTH, lerpRect, prog} from '../theme';
import {ClipName, clipSrc, markSec} from './clips';
import {ClipVideo, Cut} from './cut';
import {R, SHADOW} from './Stage';

/* Window that shows the product screen (a recording or drawn `content`) in 1920x1080 product coordinates.
   - The window is 82% of the video width and leaves the bottom strip free for captions.
   - shots: the area to show per frame. Starts at 'full', then moves to each target over dur frames (default 18).
   - clip + from/lead/cut pick the recording. Without clip, `content` is drawn in the same coordinates.
   - children (Highlight, Cover) are drawn inside the window and follow the camera. */

const W = Math.round(WIDTH * 0.82);
const H = Math.round((W * HEIGHT) / WIDTH);
export const WIN = {x: Math.round((WIDTH - W) / 2), y: Math.round(HEIGHT * 0.033), w: W, h: H};
export const PRODUCT = {w: 1920, h: 1080};
export const FULL: Rect = {x: 0, y: 0, w: PRODUCT.w, h: PRODUCT.h};

export type Shot = {at: number; view: Rect | 'full'; dur?: number};

type Camera = {view: Rect; s: number};
const CameraCtx = createContext<Camera>({view: FULL, s: WIN.w / FULL.w});
export const useCamera = () => useContext(CameraCtx);

/** Product-space rect to window-space box. */
export const toWindow = (cam: Camera, r: Rect) => ({
  left: (r.x - cam.view.x) * cam.s,
  top: (r.y - cam.view.y) * cam.s,
  width: r.w * cam.s,
  height: r.h * cam.s,
});

const viewAt = (f: number, shots: Shot[]): Rect => {
  const rectOf = (v: Shot['view']) => (v === 'full' ? FULL : v);
  let cur = rectOf(shots[0]?.view ?? 'full');
  for (let i = 1; i < shots.length; i++) {
    const s = shots[i];
    if (f < s.at) break;
    cur = lerpRect(cur, rectOf(s.view), prog(f, s.at, s.dur ?? 18));
  }
  return cur;
};

export const ProductWindow: React.FC<{
  clip?: ClipName;
  content?: React.ReactNode;
  from?: string | number;
  lead?: number;
  cut?: Cut;
  shots?: Shot[];
  children?: React.ReactNode;
}> = ({clip, content, from = 0, lead = 0, cut, shots = [{at: 0, view: 'full'}], children}) => {
  const f = useCurrentFrame();
  const startSec = clip ? (typeof from === 'number' ? from : markSec(clip, from)) + lead : 0;
  const view = viewAt(f, shots);
  // If the area is taller than the window ratio, fit the height and center horizontally
  const s = Math.min(WIN.w / view.w, WIN.h / view.h);
  const cx = view.x + view.w / 2 - WIN.w / s / 2;
  const cy = view.y + view.h / 2 - WIN.h / s / 2;
  const cam: Camera = {view: {x: cx, y: cy, w: WIN.w / s, h: WIN.h / s}, s};
  const o = prog(f, 0, 8);
  return (
    <AbsoluteFill style={{background: C.paper, opacity: o}}>
      <div
        style={{
          position: 'absolute',
          left: WIN.x,
          top: WIN.y,
          width: WIN.w,
          height: WIN.h,
          overflow: 'hidden',
          borderRadius: R.large * 2,
          boxShadow: SHADOW,
          background: C.bg,
        }}
      >
        <div
          style={{
            position: 'absolute',
            left: -cam.view.x * s,
            top: -cam.view.y * s,
            width: PRODUCT.w,
            height: PRODUCT.h,
            transform: `scale(${s})`,
            transformOrigin: '0 0',
          }}
        >
          {clip ? (
            <ClipVideo src={staticFile(clipSrc(clip))} cut={cut} startFrom={Math.round(startSec * FPS)} style={{width: PRODUCT.w, height: PRODUCT.h}} />
          ) : (
            <div style={{width: PRODUCT.w, height: PRODUCT.h, position: 'relative', overflow: 'hidden'}}>{content}</div>
          )}
        </div>
        <CameraCtx.Provider value={cam}>{children}</CameraCtx.Provider>
      </div>
    </AbsoluteFill>
  );
};
