import scriptJson from '../script.json';
import {FPS} from '../theme';
import {lineFrames} from './Line';

/* Narration text comes from src/script.json, generated from the scenario.
   Scenes read their lines here instead of retyping them, so captions cannot drift from the script. */

export type ScriptLine = {id: string; text: string};
type Script = {scenes: {index: number; title: string; lines: ScriptLine[]}[]};
const script = scriptJson as unknown as Script;

/** Lines of one scene (1-based index, as numbered in the scenario). Empty when the scene is missing. */
export const sceneLines = (index: number): ScriptLine[] => script.scenes.find((s) => s.index === index)?.lines ?? [];

/** Scene numbers in scenario order. */
export const sceneIndexes = (): number[] => script.scenes.map((s) => s.index);

/** Scene heading from the scenario. */
export const sceneTitle = (index: number): string => script.scenes.find((s) => s.index === index)?.title ?? '';

export type PlacedLine = ScriptLine & {inAt: number; frames: number};

/** Places lines one after another from `start`, leaving `gapSec` between them.
    Lengths come from the audio when it exists and from the text estimate before that. */
export const placeLines = (lines: ScriptLine[], start = 0, gapSec = 0.3): {placed: PlacedLine[]; end: number} => {
  let at = start;
  const placed = lines.map((l) => {
    const frames = lineFrames(l.id, l.text);
    const p = {...l, inAt: at, frames};
    at += frames + Math.round(gapSec * FPS);
    return p;
  });
  return {placed, end: at};
};
