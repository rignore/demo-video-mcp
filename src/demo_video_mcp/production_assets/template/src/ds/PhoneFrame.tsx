import React from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame} from 'remotion';
import {C, FPS, Rect, prog} from '../theme';
import {ClipName, clipSrc, markSec} from './clips';
import {ClipVideo, Cut} from './cut';
import {Abs, LOGICAL, Layer, R, SHADOW, fade} from './Stage';

/* Portrait recording (780x1688) inside a phone frame, with who/what text on the right.
   - who: person and role, time: time in the story, title/body: what happens in this scene.
   - zooms: stretches where app text must be readable. A border marks the area (recording coordinates)
     and a magnified card appears beside the phone. Zooming inside the phone would crop text.
   - Without clip, `content` (drawn in 780x1688 coordinates) is shown instead of a recording. */

const CLIP_W = 780;
const CLIP_H = 1688;
const PHONE = {h: 432, bezel: 6};
const SCREEN_H = PHONE.h - PHONE.bezel * 2;
const SCREEN_W = Math.round((SCREEN_H * CLIP_W) / CLIP_H);
const SIDE_W = 400; // side card width (logical)
const GAP = 48;

export type PhoneZoom = {at: number; until: number; rect: Rect};

type MediaProps = {src?: string; content?: React.ReactNode; startFrom: number; cut?: Cut};

/** Recording or drawn content laid out at width w (height follows the 780x1688 ratio), top-left at (left, top). */
const Media: React.FC<MediaProps & {left: number; top: number; w: number}> = ({src, content, startFrom, cut, left, top, w}) => {
  const k = w / CLIP_W;
  if (src) {
    return <ClipVideo src={src} startFrom={startFrom} cut={cut} style={{position: 'absolute', left, top, width: w, height: CLIP_H * k}} />;
  }
  return (
    <div style={{position: 'absolute', left, top, width: CLIP_W, height: CLIP_H, transform: `scale(${k})`, transformOrigin: '0 0', overflow: 'hidden'}}>{content}</div>
  );
};

/** Shows only `rect` of the recording at the given width. */
const ClipCrop: React.FC<MediaProps & {rect: Rect; width: number}> = ({rect, width, ...m}) => {
  const k = width / rect.w;
  return (
    <div style={{position: 'relative', width, height: rect.h * k, overflow: 'hidden'}}>
      <Media {...m} left={-rect.x * k} top={-rect.y * k} w={CLIP_W * k} />
    </div>
  );
};

export const PhoneFrame: React.FC<{
  clip?: ClipName;
  content?: React.ReactNode;
  from?: string | number;
  lead?: number;
  cut?: Cut;
  who: string;
  time: string;
  title: string;
  body?: string;
  zooms?: PhoneZoom[];
}> = ({clip, content, from = 0, lead = 0, cut, who, time, title, body, zooms = []}) => {
  const f = useCurrentFrame();
  const startSec = clip ? (typeof from === 'number' ? from : markSec(clip, from)) + lead : 0;
  const media: MediaProps = {src: clip ? staticFile(clipSrc(clip)) : undefined, content, startFrom: Math.round(startSec * FPS), cut};
  const o = prog(f, 0, 8);

  const phoneW = SCREEN_W + PHONE.bezel * 2;
  const left = Math.round((LOGICAL.w - (phoneW + GAP + SIDE_W)) / 2);
  const top = (LOGICAL.h - 84 - PHONE.h) / 2;
  const sideX = left + phoneW + GAP;

  // Active zoom and its progress (0 to 1)
  const zoom = zooms.find((z) => f >= z.at - 1 && f < z.until + 12);
  const zp = zoom ? fade(f, zoom.at, zoom.until, 12) : 0;
  // Hide the side text in the short gap between back-to-back zooms so it does not flicker
  const between = zooms.some((z, i) => i > 0 && z.at - zooms[i - 1].until < FPS && f >= zooms[i - 1].until && f <= z.at + 12);
  const textIn = between ? 0 : fade(f, 8, undefined, 10) * Math.max(0, 1 - zp * 2);

  const screenK = SCREEN_W / CLIP_W;
  const cardH = zoom ? zoom.rect.h * (SIDE_W / zoom.rect.w) : 0;

  return (
    <AbsoluteFill style={{background: C.paper, opacity: o}}>
      <Layer>
        <Abs
          style={{
            left,
            top,
            width: phoneW,
            height: PHONE.h,
            padding: PHONE.bezel,
            boxSizing: 'border-box',
            background: C.ink,
            borderRadius: R.xlarge,
            boxShadow: SHADOW,
          }}
        >
          <div style={{position: 'relative', width: SCREEN_W, height: SCREEN_H, overflow: 'hidden', borderRadius: R.large, background: C.bg}}>
            <Media {...media} left={0} top={0} w={SCREEN_W} />
            {zoom && zp > 0 && (
              <div
                style={{
                  position: 'absolute',
                  left: zoom.rect.x * screenK + 2,
                  top: zoom.rect.y * screenK,
                  width: zoom.rect.w * screenK - 4,
                  height: zoom.rect.h * screenK,
                  boxSizing: 'border-box',
                  border: `2px solid ${C.brand}`,
                  borderRadius: R.small,
                  opacity: zp,
                }}
              />
            )}
          </div>
        </Abs>

        {textIn > 0 && (
          <Abs style={{left: sideX, top: top + PHONE.h / 2 - 56, width: SIDE_W, opacity: textIn, transform: `translateY(${(1 - textIn) * 6}px)`}}>
            <div style={{display: 'flex', gap: 8, alignItems: 'baseline'}}>
              <span style={{fontSize: 14, fontWeight: 600, color: C.brand}}>{who}</span>
              <span style={{fontSize: 14, fontWeight: 400, color: C.inkSub}}>{time}</span>
            </div>
            <div style={{marginTop: 12, fontSize: 20, fontWeight: 600, color: C.ink, wordBreak: 'keep-all'}}>{title}</div>
            {body && <div style={{marginTop: 12, fontSize: 15, lineHeight: 1.5, color: C.inkSub, wordBreak: 'keep-all'}}>{body}</div>}
          </Abs>
        )}

        {zoom && zp > 0 && (
          <Abs
            style={{
              left: sideX,
              top: top + (PHONE.h - cardH) / 2,
              width: SIDE_W,
              opacity: zp,
              transform: `scale(${0.96 + 0.04 * zp})`,
              transformOrigin: 'left center',
              overflow: 'hidden',
              borderRadius: R.large,
              border: `2px solid ${C.brand}`,
              boxShadow: SHADOW,
              background: C.bg,
            }}
          >
            <ClipCrop {...media} rect={zoom.rect} width={SIDE_W} />
          </Abs>
        )}
      </Layer>
    </AbsoluteFill>
  );
};
