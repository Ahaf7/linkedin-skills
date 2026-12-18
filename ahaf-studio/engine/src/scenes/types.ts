import type {Cue} from '../library/Stage';

export type SceneProps = {
  cues: Cue[]; // phrase timings (frames, relative to the scene start)
  dur: number; // scene length in frames
  onscreen?: {text: string; cue?: number}[]; // documentation of on-screen text (drawn by the scene component)
  brand?: {logo?: string; outro?: string}; // official logo and outro, when the git-ignored brand files are present
  plate?: string; // rendered 3D plate in public/ (three-d/render.py), when the scene has "plate3d"
  fromStill?: string; // picture in public/ the scene opens on (scene-to-diagram transition), project.json from_still
};

/** Start frame of phrase i (falls back to an even spread when timings are missing). */
export const at = (p: SceneProps, i: number) => p.cues[i]?.start ?? Math.round((p.dur / Math.max(1, p.cues.length || 4)) * i);
export const endOf = (p: SceneProps, i: number) => p.cues[i]?.end ?? at(p, i + 1);

/** Camera transform for an SVG group: look at (fx, fy) with zoom z. */
export const cam = (z: number, fx: number, fy: number) => `translate(540,960) scale(${z}) translate(${-fx},${-fy})`;
