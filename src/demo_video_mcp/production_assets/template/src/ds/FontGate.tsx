import React, {useEffect, useState} from 'react';
import {continueRender, delayRender, staticFile} from 'remotion';
import {FONT_FACE, FONT_FILE} from '../theme';

let loading: Promise<void> | null = null;

/** Holds frame capture until the theme font file (under public/) is loaded. No-op when fontFile is null. */
export const FontGate: React.FC<{children: React.ReactNode}> = ({children}) => {
  const [handle] = useState(() => delayRender('font'));
  useEffect(() => {
    if (!FONT_FILE) {
      continueRender(handle);
      return;
    }
    loading ??= new FontFace(FONT_FACE, `url(${staticFile(FONT_FILE)})`, {weight: '100 900'})
      .load()
      .then((ff) => {
        (document.fonts as unknown as {add: (face: FontFace) => void}).add(ff);
      });
    loading.catch(() => {}).finally(() => continueRender(handle));
  }, [handle]);
  return <>{children}</>;
};
