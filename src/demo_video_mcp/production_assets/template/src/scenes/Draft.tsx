import React from 'react';
import {Sequence} from 'remotion';
import {C, FPS, ML, MT, T} from '../theme';
import {Line, SceneTitle, Stage, placeLines, sceneLines, sceneTitle} from '../ds';

/* Default scene for a scenario scene that has no component of its own yet:
   a title card, then the scene title on an empty stage with the narration lines as captions.
   It exists so that the scenario alone renders a silent cut with real timing.
   Replace it by registering a scene component in src/Video.tsx. */

const CARD = Math.round(2.5 * FPS);
const LEAD_IN = Math.round(0.5 * FPS);
const TAIL = Math.round(0.5 * FPS);

const layout = (index: number) => placeLines(sceneLines(index), CARD + LEAD_IN);

export const draftDuration = (index: number) => layout(index).end + TAIL;

export const Draft: React.FC<{index: number}> = ({index}) => {
  const {placed} = layout(index);
  const title = sceneTitle(index);
  return (
    <Stage surface="light">
      <Sequence from={0} durationInFrames={CARD}>
        <SceneTitle no={index} lines={[title]} duration={CARD} />
      </Sequence>
      <Sequence from={CARD}>
        <div style={{position: 'absolute', left: ML, top: MT, right: ML, color: C.ink, ...T.title}}>{title}</div>
        <div style={{position: 'absolute', left: ML, right: ML, top: MT + 120, bottom: 220, border: `2px dashed ${C.paperRule}`, borderRadius: 16, display: 'flex', alignItems: 'center', justifyContent: 'center', color: C.inkSub, ...T.label}}>
          Scene {index}: stage not built yet
        </div>
      </Sequence>
      {placed.map((l) => (
        <Line key={l.id} id={l.id} text={l.text} inAt={l.inAt} />
      ))}
    </Stage>
  );
};
