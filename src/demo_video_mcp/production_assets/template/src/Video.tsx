import React from 'react';
import {Series} from 'remotion';
import {sceneIndexes} from './ds';
import {Draft, draftDuration} from './scenes/Draft';
import {SAMPLE_DURATION, Sample} from './scenes/Sample';

type Scene = {id: string; duration: number; Comp: React.FC};

/* Scenes built for this video, by scenario scene number.
   A scene that is not listed here renders as a Draft (title and captions only),
   so the silent cut always covers the whole scenario.
   Example: const BUILT: Record<number, Scene> = {1: {id: 'scene-1', duration: SCENE1_DURATION, Comp: Scene1}}; */
const BUILT: Record<number, Scene> = {};

const fromScenario: Scene[] = sceneIndexes().map((i) => BUILT[i] ?? {id: `draft-${i}`, duration: draftDuration(i), Comp: () => <Draft index={i} />});

// Before a scenario is validated there is no script, so the component sample plays instead.
const SCENES: Scene[] = fromScenario.length ? fromScenario : [{id: 'sample', duration: SAMPLE_DURATION, Comp: Sample}];

export const VIDEO_DURATION = SCENES.reduce((n, s) => n + s.duration, 0);

export const Video: React.FC = () => (
  <Series>
    {SCENES.map(({id, duration, Comp}) => (
      <Series.Sequence key={id} durationInFrames={duration}>
        <Comp />
      </Series.Sequence>
    ))}
  </Series>
);
