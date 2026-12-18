// Type v2 trial (founder's decision, 2026-12-18; projects/type-test): Reem Kufi titles, El Messiri numbers and
// subtitles, Aref Ruqaa kept for documents only (none in this story beat). Warm ivory, thin dark edge, soft shadow,
// one aged-gold accent at a time, titles that arrive with a calm rise tied to the camera. The two scenes show the
// hybrid style too: the 3D plate, then a scene-to-diagram dissolve into a 2D map of the queue.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {BAND2, C, NUM2, SAFE, TITLE2} from '../theme';
import {easeOut, fadeIn, fadeOut, keys, tw} from '../lib/anim';
import {Svg} from '../library/Stage';
import {CanalTop, Dust, EverGivenTop, ShipTop} from '../library/Canal';
import {DustStreaks, Plate} from './Plate3D';
import {at, cam, endOf, SceneProps} from './types';

/** Calm arrival: fade, a short rise and a soft focus pull; no letter tracking (it would break Arabic joins). */
const reveal = (f: number, t0: number, dur = 20): React.CSSProperties => {
  const k = tw(f, [t0, t0 + dur], [0, 1], easeOut);
  return {opacity: k, translate: `0 ${(1 - k) * 24}px`, filter: k < 1 ? `blur(${(1 - k) * 7}px)` : undefined};
};

/** Soft dark scrim behind the top text block: the contrasting ground the directive asks for, without a box. */
const TopScrim: React.FC<{o?: number}> = ({o = 1}) => (
  <AbsoluteFill style={{opacity: o, background: 'linear-gradient(180deg, rgba(10,10,9,0.62) 0%, rgba(10,10,9,0.34) 20%, rgba(10,10,9,0) 34%)'}} />
);

const RIGHT = SAFE.right - 40;

// ------------------------------------------------------------------ 1. the grounding, 3D plate
export const EgGrounding3DV2: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const storm = keys(f, [[0, 0.12], [c1 - 4, 0.2], [c1 + 14, 0.75], [p.dur, 0.6]]);
  const drift = tw(f, [0, p.dur], [0, -10]); // the text block rides the slow camera push
  const titleO = fadeOut(f, c1 + 14, 12);
  // the hull meets the bank near the end of «جنحت … فسدّتها»: a short decaying shake, with impact_soft in the mix
  const hit = endOf(p, 2) - 14;
  const amp = f >= hit ? 9 * Math.exp(-(f - hit) / 5) : 0;
  const shake = `${Math.sin(f * 2.7) * amp}px ${Math.cos(f * 3.9) * amp * 0.7}px`;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{scale: '1.02', translate: shake}}>
        <Plate src={p.plate} />
      </AbsoluteFill>
      <DustStreaks f={f} o={storm} id="t3d" />
      <TopScrim />
      <div style={{position: 'absolute', right: RIGHT, top: SAFE.top + 30, width: 1080 - RIGHT - SAFE.left, textAlign: 'right', translate: `0 ${drift}px`, opacity: titleO}}>
        {/* hook in the first 3 s (founder 2026-12-18): the question as text, over a horn and a low hit from frame 0 */}
        <div style={{...NUM2, fontSize: 50, ...reveal(f, 0, 14)}}>23 مارس 2021</div>
        <div style={{...TITLE2, fontSize: 80, marginTop: 4, whiteSpace: 'nowrap', ...reveal(f, 4, 16)}}>
          كيف سدّت <span style={{color: C.gold}}>سفينةٌ واحدة</span><br />قناةَ السويس؟
        </div>
      </div>
      <div style={{position: 'absolute', right: RIGHT, top: SAFE.top + 40, width: 640, display: 'flex', flexDirection: 'column',
        alignItems: 'flex-end', gap: 10, translate: `0 ${drift}px`, opacity: fadeIn(f, c1 + 30, 14) * fadeOut(f, p.dur - 2, 10)}}>
        {/* the attribution arrives 1 s after the subtitle line it sits with, smaller than the subtitle */}
        <div style={{...BAND2, fontSize: 36, lineHeight: 1.4, padding: '2px 20px 7px', direction: 'rtl', textAlign: 'right'}}>
          حسب هيئة قناة السويس:<br />رياح قوية وعاصفة ترابية
        </div>
        <div style={{...BAND2, fontSize: 30, fontWeight: 500, padding: '2px 16px 6px', color: C.silver, direction: 'rtl'}}>وتناولت التحليلات عوامل أخرى</div>
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ 2. six days, the queue: scene-to-diagram
const SX = 540, SY = 860, SHIP_L = 860, WEDGE = -50, CAN_W = 520;
const QUEUE = 9; // ships drawn per end: a diagram of the queue, not a count

export const EgDelayDiagram: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const still = 1 - tw(f, [2, 18], [0, 1]); // the last 3D frame dissolves into the map
  const z = keys(f, [[0, 1], [c1 - 10, 0.9], [c1 + 40, 0.44], [p.dur, 0.42]], easeOut);
  const day = 1 + Math.floor(tw(f, [8, c1 - 6], [0, 5.99]));
  const q = tw(f, [c1, c1 + 48], [0, 1], easeOut);
  const n = Math.round(q * 320);
  return (
    <AbsoluteFill style={{background: '#D9BE8C'}}>
      <Svg>
        <g transform={cam(z, SX, SY)}>
          <CanalTop w={CAN_W} f={f} id="tq" />
          {Array.from({length: QUEUE}).map((_, i) => {
            const show = tw(f, [c1 + i * 4, c1 + i * 4 + 12], [0, 1]);
            return (
              <g key={i} opacity={show}>
                <g transform={`translate(${SX + (i % 2 ? 70 : -70)},${-260 - i * 300}) rotate(90)`}><ShipTop L={250} seed={`qn${i}`} detail={false} /></g>
                <g transform={`translate(${SX + (i % 2 ? -70 : 70)},${1980 + i * 300}) rotate(-90)`}><ShipTop L={250} seed={`qs${i}`} detail={false} /></g>
              </g>
            );
          })}
          <g transform={`translate(${SX},${SY}) rotate(${WEDGE})`}><EverGivenTop L={SHIP_L} /></g>
          <Dust f={f} o={0.18} dir={200} id="tqd" />
        </g>
      </Svg>
      {p.fromStill && still > 0 && (
        <AbsoluteFill style={{opacity: still, scale: String(1.02 + (1 - still) * 0.06)}}>
          <Img src={staticFile(p.fromStill)} style={{width: '100%', height: '100%'}} />
        </AbsoluteFill>
      )}
      <TopScrim o={1 - still * 0.5} />
      {/* one message at a time in the top block: days and sand, then the queue */}
      <div style={{position: 'absolute', right: RIGHT, top: SAFE.top + 30, width: 760, textAlign: 'right', opacity: fadeOut(f, c1 + 2, 10)}}>
        <div style={{...NUM2, fontSize: 96, ...reveal(f, 8)}}>{`اليوم ${day}`}</div>
        <div style={{...BAND2, display: 'inline-block', fontSize: 40, padding: '2px 22px 8px', marginTop: 10, ...reveal(f, 32)}}>
          حفرٌ وسحب: أُزيل نحو 30,000 م³ من الرمال
        </div>
      </div>
      <div style={{position: 'absolute', right: RIGHT, top: SAFE.top + 30, width: 760, textAlign: 'right', opacity: fadeIn(f, c1, 8)}}>
        <div style={{...NUM2, fontSize: 132, color: C.gold, ...reveal(f, c1 + 2)}}>{`+${n}`}</div>
        <div style={{...NUM2, fontSize: 50, marginTop: -4, ...reveal(f, c1 + 10)}}>سفينة في الانتظار</div>
        <div style={{...BAND2, display: 'inline-block', fontSize: 30, fontWeight: 500, padding: '2px 16px 6px', marginTop: 12, color: C.silver,
          ...reveal(f, c1 + 30)}}>حسب هيئة قناة السويس</div>
      </div>
    </AbsoluteFill>
  );
};
