// Small animation helpers shared by every scene.
import {Easing, interpolate, random} from 'remotion';

export const ease = Easing.bezier(0.33, 0, 0.2, 1);
export const easeOut = Easing.bezier(0.16, 1, 0.3, 1);
export const easeIn = Easing.bezier(0.5, 0, 0.75, 0);

/** Clamped interpolate with a default ease. */
export const tw = (
  f: number,
  input: [number, number],
  output: [number, number],
  easing: (t: number) => number = ease,
) => interpolate(f, input, output, {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing});

/** Piecewise keyframes: [[frame, value], ...] with easing between keys. */
export const keys = (f: number, k: [number, number][], easing: (t: number) => number = ease) => {
  if (f <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (f <= k[i][0]) return tw(f, [k[i - 1][0], k[i][0]], [k[i - 1][1], k[i][1]], easing);
  }
  return k[k.length - 1][1];
};

/** Hand-drawn "line boil": a tiny offset that changes every `hold` frames (animation on threes). */
export const boil = (f: number, seed: string, amp = 0.8, hold = 3) => {
  const step = Math.floor(f / hold);
  return {
    x: (random(`${seed}-x-${step}`) - 0.5) * 2 * amp,
    y: (random(`${seed}-y-${step}`) - 0.5) * 2 * amp,
  };
};

/** Pop-in scale with a small overshoot. */
export const pop = (f: number, start: number, dur = 10) =>
  interpolate(f, [start, start + dur * 0.6, start + dur], [0, 1.08, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: Easing.bezier(0.2, 0.8, 0.3, 1),
  });

export const fadeIn = (f: number, start: number, dur = 8) => tw(f, [start, start + dur], [0, 1]);
export const fadeOut = (f: number, end: number, dur = 8) => tw(f, [end - dur, end], [1, 0]);

/** Stroke draw-on: returns strokeDashoffset for a path of length len (pathLength=1 trick). */
export const draw = (f: number, start: number, dur: number) => 1 - tw(f, [start, start + dur], [0, 1]);
