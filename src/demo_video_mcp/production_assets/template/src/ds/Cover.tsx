import React from 'react';
import {useCurrentFrame} from 'remotion';
import {C, Rect} from '../theme';
import {toWindow, useCamera} from './ProductWindow';

/* Masks a value that must not be shown. Put it inside ProductWindow; rect is in product (1920x1080) coordinates.
   It appears with no fade at inAt so the value never shows through. */

export const Cover: React.FC<{rect: Rect; inAt: number}> = ({rect, inAt}) => {
  const f = useCurrentFrame();
  const cam = useCamera();
  if (f < inAt) return null;
  return <div style={{position: 'absolute', ...toWindow(cam, rect), background: C.bg}} />;
};
