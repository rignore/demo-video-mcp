// Optional: find frames by word timings. Not needed unless you have word-level timing data.

export type WordTiming = {text: string; startMs: number; endMs?: number};

export const msToFrame = (ms: number, fps: number) => Math.round((ms / 1000) * fps);

/**
 * Returns at(phrase, after?): the frame where the space-separated phrase first starts, searching only
 * after `after` (frames). Throws when not found so a script/scene mismatch stops the render.
 */
export function makeCue(words: WordTiming[], fps: number, act: string) {
  return (phrase: string, after = 0) => {
    const parts = phrase.split(' ');
    const afterMs = (after / fps) * 1000;
    for (let i = 0; i + parts.length <= words.length; i++) {
      if (words[i].startMs < afterMs) continue;
      if (parts.every((w, k) => words[i + k].text.startsWith(w))) return msToFrame(words[i].startMs, fps);
    }
    throw new Error(`[${act}] phrase not found in narration: "${phrase}"`);
  };
}
