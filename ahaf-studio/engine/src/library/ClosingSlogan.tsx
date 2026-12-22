// THE outro of NFQ from EP.004 (founder, 2026-12-21/22: «اعتمدي هذا التوجّه رسميًا لحلقات نَفَقْ القادمة»). Fixed
// identity and motion in every episode; only the transition INTO it changes with the topic (the story's last scene
// ends by handing over a bronze ring at RING: EP.004's clock bezel becomes it).
//   before it: the discussion question is the story's last line (its own scene, outside the outro), then a short
//              cinematic pause of 0.3-0.5 s (that scene's `hold`), no fade to black;
//   1. the official identity image (unmodified) opens inside the waiting ring,
//   2. the slogan, line by line as spoken (approved EP.001 takes, BRAND.endSloganNarration, one cue per line),
//   3. the follow mark: ⊕ beside «تابع نَفَق», one light pulse, then the + turns into ✓.
// 5-6 s in all (qc: outro <= 6 s, pause 0.3-0.5 s). «تابع نَفَق» is spoken (4th cue) only if it still fits 6 s; with
// the 5.2 s slogan it does not, so it is shown without voice as the last line ends. Effects only, no music.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {BRAND} from '../brand';
import {C, FONT} from '../theme';
import {easeOut, tw} from '../lib/anim';
import {at, endOf, SceneProps} from '../scenes/types';
import {FollowMark, OutroBadge} from './ClosingShort';

export const RING = {y: 640, d: 330};                         // where every episode's transition delivers the ring
const L = {slogan: 880, follow: 1112, handle: 1196};          // every word above the captions band (1265)

export const ClosingSlogan: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const n = p.cues?.length ?? 3;
  const rows = BRAND.endSloganLines;
  const spoken = n > rows.length;                               // the follow request has its own cue
  const cF = spoken ? at(p, n - 1) : endOf(p, Math.min(n, rows.length) - 1) - 16; // ✓ done ~0.2 s after the slogan
  return (
    <AbsoluteFill style={{background: BRAND.color.void}}>
      <OutroBadge start={0} logo={p.brand?.logo} y={RING.y} d={RING.d} ready />
      <div style={{position: 'absolute', top: L.slogan, width: '100%', textAlign: 'center', direction: 'rtl',
        fontFamily: FONT.display, fontWeight: 700, lineHeight: 1.32}}>
        {rows.map((l, i) => {
          const c = at(p, Math.min(i, n - 1));
          const k = tw(f, [c - 3, c + 10], [0, 1], easeOut);
          return (
            <div key={i} style={{fontSize: i === 0 ? 58 : 52, color: i === 0 ? BRAND.color.lamp : C.ivory, opacity: k,
              translate: `0 ${(1 - k) * 14}px`, whiteSpace: 'nowrap'}}>{l}</div>
          );
        })}
      </div>
      <FollowMark at={cF} y={L.follow} handleY={L.handle} check />
    </AbsoluteFill>
  );
};
