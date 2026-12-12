import clipsJson from '../clips.json';

// Recorded clips and their marks. src/clips.json is generated when footage is imported
// (clips live in public/capture/<name>.mp4). A mark is a named time inside the recording,
// taken from the recording job's steps.
// With no clip given, ProductWindow and PhoneFrame render their `content` prop instead.

export type Mark = {name: string; sec: number};
export type ClipInfo = {marks: readonly Mark[]; width: number; height: number; seconds: number};

export const CLIPS = (clipsJson as unknown as {clips: Record<string, ClipInfo>}).clips;

export type ClipName = string;

/** Time (sec) of a named mark inside a clip. Throws on unknown names so bad edits surface at once. */
export const markSec = (clip: ClipName, name: string): number => {
  const m = CLIPS[clip]?.marks.find((x) => x.name === name);
  if (!m) throw new Error(`Clip '${clip}' has no mark '${name}'`);
  return Math.max(0, m.sec);
};

export const clipSrc = (clip: ClipName) => {
  if (!CLIPS[clip]) throw new Error(`Clip '${clip}' is not imported`);
  return `capture/${clip}.mp4`;
};
