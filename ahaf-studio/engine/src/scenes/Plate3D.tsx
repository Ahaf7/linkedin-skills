// 3D plates (founder's Cinematic 3D directive, 2026-12-17): the picture is a Blender render (three-d/render.py) and the
// engine adds what stays clearer in 2D: Arabic text, data, dust streaks, captions and sound. Text follows the house
// rule: no boxes or shadows, ink chosen for the backdrop under it (measured on the plate's stills).
import React from 'react';
import {AbsoluteFill, OffthreadVideo, random, staticFile, useCurrentFrame} from 'remotion';
import {C, FONT, SAFE} from '../theme';
import {fadeIn, fadeOut, keys} from '../lib/anim';
import {Svg} from '../library/Stage';
import {at, SceneProps} from './types';

/** The rendered plate, full frame; a plain dark frame with a note when it has not been rendered yet. */
export const Plate: React.FC<{src?: string}> = ({src}) =>
  src ? (
    <OffthreadVideo src={staticFile(src)} muted style={{width: '100%', height: '100%'}} />
  ) : (
    <AbsoluteFill style={{background: '#2A2420', color: C.paper, fontFamily: FONT.latin, fontSize: 40, justifyContent: 'center', alignItems: 'center'}}>
      3D plate not rendered
    </AbsoluteFill>
  );

/** Wind-blown dust streaks over a plate (2D, cheap): o is the storm's strength 0..1. */
export const DustStreaks: React.FC<{f: number; o: number; dir?: number; id: string; n?: number}> = ({f, o, dir = 200, id, n = 60}) => {
  if (o <= 0) return null;
  const a = (dir * Math.PI) / 180;
  return (
    <Svg>
      <g opacity={o}>
        {Array.from({length: n}).map((_, i) => {
          const sp = 20 + random(`${id}s${i}`) * 26;
          const x = ((random(`${id}x${i}`) * 1600 + Math.cos(a) * f * sp) % 1600 + 1600) % 1600 - 260;
          const y = ((random(`${id}y${i}`) * 2400 + Math.sin(a) * f * sp) % 2400 + 2400) % 2400 - 240;
          const len = 90 + random(`${id}l${i}`) * 240;
          return <line key={i} x1={x} y1={y} x2={x - Math.cos(a) * len} y2={y - Math.sin(a) * len}
            stroke="rgba(226,196,150,0.42)" strokeWidth={2 + random(`${id}w${i}`) * 5} strokeLinecap="round" />;
        })}
      </g>
    </Svg>
  );
};

// ------------------------------------------------------------------ EP.001 s04 test shot: the grounding, 23 March 2021
export const EgGrounding3D: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const storm = keys(f, [[0, 0.12], [c1 - 4, 0.2], [c1 + 14, 0.75], [p.dur, 0.6]]);
  // the date leaves before the note arrives: never two texts in the same block at once
  const dateO = fadeIn(f, 2, 10) * fadeOut(f, c1 - 10, 12);
  const noteO = fadeIn(f, c1 + 4, 12) * fadeOut(f, p.dur - 24, 12);
  // the top-right of every frame is sand (measured on the stills): dark ink, right-aligned under the safe margin
  const block: React.CSSProperties = {position: 'absolute', right: SAFE.right - 40, width: 520, textAlign: 'right', direction: 'rtl'};
  return (
    <AbsoluteFill>
      <Plate src={p.plate} />
      <DustStreaks f={f} o={storm} id="egd" />
      <div style={{...block, top: SAFE.top + 40, opacity: dateO}}>
        <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 52, color: C.umber}}>23 مارس</div>
        <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 112, lineHeight: 1, color: C.umber}}>2021</div>
      </div>
      <div style={{...block, top: SAFE.top + 40, opacity: noteO, fontFamily: FONT.arabic, fontWeight: 700, fontSize: 34, lineHeight: 1.45, color: C.umber}}>
        حسب هيئة قناة السويس:
        <br />
        رياح قوية وعاصفة ترابية
        <div style={{fontWeight: 400, fontSize: 28, marginTop: 6}}>وتناولت التحليلات عوامل أخرى</div>
      </div>
    </AbsoluteFill>
  );
};
