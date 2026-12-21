// The outro from EP.003 (founder's hybrid directive, 2026-12-18, docs/hybrid-style.md §2), after a short pause that
// ends the story (the last story scene's `hold` + `fade_out`), in a fixed order:
//   1. a discussion question on the topic (onscreen[0], `\n` between its two lines; spoken, no subtitles),
//   2. the logo: a point of light opens into the official identity image (unmodified) in a bronze ring,
//   3. the channel's slogan, line by line as spoken (founder, 2026-12-21: «شعار نَفَقْ… المفروض يطلع بالخاتمة بعد
//      سؤال النقاش وقبل طلب المتابعة»; spoken with the takes approved in EP.001),
//   4. ONE follow request: the ⊕ follow mark with the handle under it.
// Narration: <question>؟ ⏸⏸ BRAND.endSloganNarration ⏸ BRAND.endFollowNarration (prep checks it): cue 0 the
// question, one cue per slogan line, the LAST cue the follow request. The logo opens as the question ends.
// EP.003 v1 had no slogan (<question>؟ ⏸⏸ follow, two cues): with two cues the slogan rows are left out.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {BRAND} from '../brand';
import {C, FONT, TITLE2} from '../theme';
import {easeOut, tw} from '../lib/anim';
import {at, endOf, SceneProps} from '../scenes/types';
import {FollowMark, OutroBadge} from './ClosingShort';

// every word above the captions band (1265), though the outro has no subtitles
const WITH = {q: 230, badge: 640, d: 250, slogan: 820, follow: 1090, handle: 1188};   // question, logo, slogan, follow
const BARE = {q: 300, badge: 840, d: 330, slogan: 0, follow: 1080, handle: 1160};     // EP.003 v1: no slogan

export const ClosingQuestion: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const n = p.cues?.length ?? 2;
  const mid = Math.max(0, n - 2);                       // identity cues between the question and the follow request
  const L = mid ? WITH : BARE;
  const c0 = at(p, 0), q1 = endOf(p, 0), cF = at(p, n - 1);
  const rows = mid === BRAND.endSloganLines.length ? BRAND.endSloganLines : mid ? [BRAND.slogan] : [];
  const lines = (p.onscreen?.[0]?.text ?? '').split('\n');
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{opacity: tw(f, [0, 12], [0, 1]),
        background: 'radial-gradient(70% 30% at 50% 22%, rgba(120,81,49,0.32) 0%, rgba(20,19,17,0.9) 60%, #000 100%)'}} />
      <OutroBadge start={q1 - 6} logo={p.brand?.logo} y={L.badge} d={L.d} />
      <div style={{position: 'absolute', top: L.q, left: 70, right: 70, textAlign: 'center'}}>
        {lines.map((l, i) => {
          const k = tw(f, [c0 - 4 + i * 14, c0 + 14 + i * 14], [0, 1], easeOut);
          return (
            <div key={i} style={{...TITLE2, fontSize: 72, color: i === lines.length - 1 ? C.gold : C.ivory, opacity: k,
              translate: `0 ${(1 - k) * 18}px`}}>{l}</div>
          );
        })}
      </div>
      {rows.length > 0 && (
        <div style={{position: 'absolute', top: L.slogan, width: '100%', textAlign: 'center', direction: 'rtl',
          fontFamily: FONT.display, fontWeight: 700, lineHeight: 1.32}}>
          {rows.map((l, i) => {
            const c = at(p, 1 + Math.min(i, mid - 1));
            const k = tw(f, [c - 3, c + 10], [0, 1], easeOut);
            return (
              <div key={i} style={{fontSize: i === 0 ? 58 : 52, color: i === 0 ? BRAND.color.lamp : C.ivory, opacity: k,
                translate: `0 ${(1 - k) * 14}px`, whiteSpace: 'nowrap'}}>{l}</div>
            );
          })}
        </div>
      )}
      <FollowMark at={cF} y={L.follow} handleY={L.handle} />
    </AbsoluteFill>
  );
};
