// The merged outro of every video from EP.002 (founder's fixed prompt + amendment, 2026-12-16, docs/malath-prompt.md):
// ONE sequence, no gap: the video's own closing question, then the slogan, then ONE request (usually follow).
// Narration: <question> ⏸⏸ BRAND.endSloganNarration ⏸ BRAND.endFollowNarration. Cues: 0 and 1 the question (two
// phrases), then one cue per slogan phrase (each shows its line of BRAND.endSloganLines), the LAST cue the follow
// request. The question text comes from project.json onscreen[0] ("\n" = line).
// Phase 1: the official outro video plays unaltered (scaled to fit) with the question, then the slogan, under it.
// On the reveal the official identity image (unmodified) takes the emblem's exact place and settles as the channel
// badge; the slogan and the question slide up under it, the follow pill (with the handle) pops, a hand taps it,
// it turns to «تمّت المتابعة» and the badge ring lights up. No comment/like/subscribe card: one request only.
// No subtitles (every spoken word is written on screen as a title).
import React from 'react';
import {AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Video} from '@remotion/media';
import {BRAND} from '../brand';
import {C, FONT, SAFE} from '../theme';
import {easeOut, fadeIn, pop, tw} from '../lib/anim';
import {NoirBg, Svg} from './Stage';
import {Spotlight} from './Harbor';
import {Hand, press, Ripple} from './Engage';
import {at, SceneProps} from '../scenes/types';

const B = BRAND.color;
const T = BRAND.cta;
// official outro framing: 1760x990 master scaled to 1500 wide (unaltered picture), centred, top 150
const K = 1500 / 1760;
const VW = 1760 * K, VH = 990 * K, VTOP = 150;
// emblem inside the official outro (measured at 5.0 s on the 1760 framing) and inside the identity image
const EM = {x: 540 + (534.5 - 540) * K, y: VTOP + (638.1 - 150) * K, d: 863.5 * K};
const ID = {cx: 0.4936, cy: 0.4924, d: 0.983};
const BADGE = {x: 540, y: 440, d: 320};
// text rows, top to bottom in the order they are spoken: question, slogan (three lines), follow pill.
// Phase 1 under the video -> phase 2 under the badge; inside the safe area (no subtitles in this scene).
const QUEST = {y1: 1010, y2: BADGE.y + BADGE.d / 2 + 28};
const SLOGAN = {y1: 1172, y2: QUEST.y2 + 156};
const PILL = {x: 540, y: SLOGAN.y2 + 300};

export const ClosingFollow: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const {outro, logo} = p.brand ?? {};
  const xA = Math.round(4.9 * 30), xB = xA + 10; // crossfade video -> identity image before the outro's own fade
  const mvA = xB + 4, mvB = mvA + 24;
  const k = outro ? tw(f, [mvA, mvB], [0, 1], easeOut) : tw(f, [Math.max(mvA, at(p, 2)), Math.max(mvA, at(p, 2)) + 24], [0, 1], easeOut);
  const cx = interpolate(k, [0, 1], [EM.x, BADGE.x]), cy = interpolate(k, [0, 1], [EM.y, BADGE.y]);
  const D = interpolate(k, [0, 1], [EM.d, BADGE.d]), size = D / ID.d;
  const idOpacity = outro ? tw(f, [xA, xB], [0, 1]) : fadeIn(f, 0, 14);
  const phase2 = k;

  const qLines = (p.onscreen?.[0]?.text ?? T.question).split('\n');
  const last = Math.max(3, p.cues.length - 1);
  const sLines = BRAND.endSloganLines;
  const slAt = sLines.map((_, i) => at(p, Math.min(2 + i, last - 1)));
  const q0 = at(p, 0), q1 = at(p, 1), fo = at(p, last);
  const pillIn = Math.max(mvB - 6, fo - 10);
  const tF = Math.max(fo + 16, pillIn + 14);
  const onF = f >= tF + 2;
  const lit = tw(f, [tF + 2, tF + 14], [0, 1]);
  const out = tF + 34;
  const TAP = {x: PILL.x + 120, y: PILL.y + 28};
  const hx = interpolate(f, [tF - 22, tF - 2, tF + 12, out], [1120, TAP.x, TAP.x, 1160], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  const hy = interpolate(f, [tF - 22, tF - 2, tF + 12, out], [1240, TAP.y, TAP.y, 1180], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: easeOut});
  const hs = Math.abs(f - tF) < 3 ? 0.9 : 1;

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{opacity: phase2}}><NoirBg grid={false} /></AbsoluteFill>
      <Svg>
        <g opacity={phase2}>
          <Spotlight cx={BADGE.x} cy={BADGE.y} rx={430} ry={400} id="cf" opacity={0.22} />
          <circle cx={BADGE.x} cy={BADGE.y} r={BADGE.d / 2 + 14} fill="none" stroke={lit > 0 ? B.lamp : B.bronze}
            strokeWidth={4 + 3 * lit} opacity={0.55 + 0.45 * lit} />
          {lit > 0 && lit < 1 && (
            <circle cx={BADGE.x} cy={BADGE.y} r={BADGE.d / 2 + 14 + 60 * lit} fill="none" stroke={B.lamp} strokeWidth={6 * (1 - lit)}
              opacity={1 - lit} />
          )}
        </g>
      </Svg>

      {/* phase 1: the official outro, unaltered */}
      {outro ? (
        <Sequence durationInFrames={xB + 2}>
          <div style={{position: 'absolute', left: 0, top: VTOP, width: 1080, height: VH, overflow: 'hidden', opacity: 1 - tw(f, [xA, xB], [0, 1]),
            WebkitMaskImage: `linear-gradient(180deg, rgba(0,0,0,0) 0px, #000 ${70 * K}px, #000 ${920 * K}px, rgba(0,0,0,0) ${VH}px)`}}>
            <Video src={staticFile(outro)} muted style={{position: 'absolute', left: (1080 - VW) / 2, top: 0, width: VW, height: VH}} />
          </div>
        </Sequence>
      ) : null}

      {/* the official identity image (unmodified), exactly on the outro's emblem, then the channel badge */}
      {logo ? (
        <Img src={staticFile(logo)} style={{position: 'absolute', left: cx - ID.cx * size, top: cy - ID.cy * size, width: size, height: size,
          clipPath: `circle(${(ID.d / 2) * 100}% at ${ID.cx * 100}% ${ID.cy * 100}%)`, opacity: idOpacity}} />
      ) : (
        <div style={{position: 'absolute', left: cx - D / 2, top: cy - D / 2, width: D, height: D, borderRadius: '50%', opacity: idOpacity,
          display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', background: B.void,
          border: `6px solid ${B.bronze}`}}>
          <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: D * 0.22, color: C.gold}}>{BRAND.name.ar}</div>
          <div style={{fontFamily: FONT.logo, fontWeight: 700, fontSize: D * 0.08, letterSpacing: D * 0.025, color: C.bronze}}>{BRAND.name.en}</div>
        </div>
      )}

      {/* beat 2: the full slogan, line by line as spoken, under the question at every moment (the rows never cross) */}
      <div style={{position: 'absolute', top: interpolate(k, [0, 1], [SLOGAN.y1, SLOGAN.y2]), width: '100%', textAlign: 'center',
        direction: 'rtl', fontFamily: FONT.arabic, fontWeight: 700, lineHeight: 1.3, color: C.glow, textShadow: '0 2px 14px rgba(0,0,0,0.8)'}}>
        {sLines.map((l, i) => (
          <div key={i} style={{fontSize: i === 0 ? 58 : 50, opacity: fadeIn(f, slAt[i] - 2, 8),
            translate: `0 ${tw(f, [slAt[i] - 2, slAt[i] + 8], [14, 0])}px`}}>{l}</div>
        ))}
      </div>

      {/* beat 1: the video's closing question (the comment invitation itself) */}
      <div style={{position: 'absolute', top: interpolate(k, [0, 1], [QUEST.y1, QUEST.y2]), left: SAFE.left, right: SAFE.right - 80,
        textAlign: 'center', direction: 'rtl', fontFamily: FONT.display, fontWeight: 700, fontSize: 52, lineHeight: 1.22,
        color: '#EFE6D6', textShadow: '0 2px 14px rgba(0,0,0,0.85)'}}>
        {qLines.map((l, i) => {
          const t0 = i === 0 ? q0 : q1;
          return <div key={i} style={{opacity: fadeIn(f, t0 - 2, 8), translate: `0 ${tw(f, [t0 - 2, t0 + 8], [16, 0])}px`}}>{l}</div>;
        })}
      </div>

      {/* beat 3: the one request: follow (pill with the handle, like a channel profile) */}
      <div style={{position: 'absolute', left: PILL.x, top: PILL.y, translate: '-50% -50%', opacity: fadeIn(f, pillIn, 8),
        scale: String(pop(f, pillIn, 10) * press(f, tF)), direction: 'rtl', whiteSpace: 'nowrap',
        background: onF ? B.lamp : 'rgba(27,27,25,0.95)', border: `4px solid ${onF ? B.parchment : B.bronzeLit}`, borderRadius: 50,
        padding: '8px 36px 14px', display: 'flex', alignItems: 'center', gap: 22}}>
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 42, color: onF ? C.ink : B.lamp}}>{onF ? `✓ ${T.followed}` : `+ ${T.follow}`}</span>
        <span style={{width: 3, height: 40, background: onF ? C.ink : B.bronze, opacity: 0.6}} />
        <span style={{fontFamily: FONT.latin, fontWeight: 800, fontSize: 36, color: onF ? C.ink : B.gold, direction: 'ltr'}}>{BRAND.handle}</span>
      </div>

      <Svg>
        <Ripple f={f} t={tF} x={TAP.x} y={PILL.y} />
        <Hand x={hx} y={hy} s={hs} o={tw(f, [tF - 22, tF - 14], [0, 1]) * (1 - tw(f, [out - 8, out], [0, 1]))} />
      </Svg>
    </AbsoluteFill>
  );
};
