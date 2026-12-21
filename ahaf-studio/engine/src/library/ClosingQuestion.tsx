// The outro from EP.003 (founder's hybrid directive, 2026-12-18, docs/hybrid-style.md §2): 5-6 s in a fixed order,
// after a short pause that ends the story (the last story scene's `hold` + `fade_out`):
//   1. a discussion question on the topic (onscreen[0], `\n` between its two lines; spoken, no subtitles),
//   2. the logo: a point of light opens into the official identity image (unmodified) in a bronze ring,
//   3. ONE follow request: the ⊕ follow mark with the handle under it.
// Narration: <question>؟ ⏸⏸ BRAND.endFollowNarration (prep checks it). The logo opens in the ⏸⏸ between the two.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, TITLE2} from '../theme';
import {easeOut, tw} from '../lib/anim';
import {at, endOf, SceneProps} from '../scenes/types';
import {FollowMark, OutroBadge} from './ClosingShort';

const Q_Y = 300, BADGE_Y = 840, BADGE_D = 330, FOLLOW_Y = 1080, HANDLE_Y = 1160; // all above the captions band (1265)

export const ClosingQuestion: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1), q1 = endOf(p, 0);
  const lines = (p.onscreen?.[0]?.text ?? '').split('\n');
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{opacity: tw(f, [0, 12], [0, 1]),
        background: 'radial-gradient(70% 30% at 50% 22%, rgba(120,81,49,0.32) 0%, rgba(20,19,17,0.9) 60%, #000 100%)'}} />
      <OutroBadge start={q1 - 6} logo={p.brand?.logo} y={BADGE_Y} d={BADGE_D} />
      <div style={{position: 'absolute', top: Q_Y, left: 70, right: 70, textAlign: 'center'}}>
        {lines.map((l, i) => {
          const k = tw(f, [c0 - 4 + i * 14, c0 + 14 + i * 14], [0, 1], easeOut);
          return (
            <div key={i} style={{...TITLE2, fontSize: 76, color: i === lines.length - 1 ? C.gold : C.ivory, opacity: k,
              translate: `0 ${(1 - k) * 18}px`}}>{l}</div>
          );
        })}
      </div>
      <FollowMark at={c1} y={FOLLOW_Y} handleY={HANDLE_Y} />
    </AbsoluteFill>
  );
};
