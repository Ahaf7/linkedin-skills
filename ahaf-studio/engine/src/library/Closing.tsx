// The ONE closing of every NFQ video (founder, 2026-12-16, v5): the official outro and the closing request are a
// single scene, never two. Phase 1: the official outro video plays unaltered with the official slogan under it.
// On the reveal the official identity image (unmodified) takes the emblem's exact place, then settles to the top
// as the channel badge. Phase 2: the unified question and the interactive request around that same emblem: a hand
// taps comment (lights up), like (changes colour), subscribe (turns into a ringing bell) and follow (the follow
// pill under the emblem, with the channel handle, turns to "followed" and the ring around the emblem lights up).
// Narration = BRAND.sloganNarration ⏸⏸ BRAND.cta.narration: cues 0-2 the slogan, 3 question, 4 comments,
// 5 like + subscribe, 6 follow. Subtitles (SceneView) cover the request only: prep sets captionsFrom 3. Generic icons only: no platform logo or platform UI is copied.
import React from 'react';
import {AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {Video} from '@remotion/media';
import {BRAND} from '../brand';
import {C, FONT, SAFE} from '../theme';
import {easeOut, fadeIn, keys, pop, tw} from '../lib/anim';
import {NoirBg, Svg} from './Stage';
import {Spotlight} from './Harbor';
import {BellIcon, BubbleIcon, Burst, Hand, press, Ripple, ThumbIcon} from './Engage';
import {at, endOf, SceneProps} from '../scenes/types';

const B = BRAND.color;
const T = BRAND.cta;
const S = 3; // first cue of the request (after the three slogan phrases)

// official outro framing (same as the Outro scene): 1760x990 video, centred, top 150
const VW = 1760, VH = 990, VTOP = 150;
// emblem inside that framing (measured on the official outro at 5.0 s) and inside the identity image
const EM = {x: 534.5, y: 638.1, d: 863.5};
const ID = {cx: 0.4936, cy: 0.4924, d: 0.983};
// phase 2 layout
const BADGE = {x: 540, y: 480, d: 380};
const Q_TOP = SAFE.top + 18;
const ROW = 985; // button row centre (card 865-1165, labels end ~1115, captions from 1265)
const LIKE = {x: 800, y: ROW}, COMMENT = {x: 620, y: ROW}, SUB = {x: 350, y: ROW};
const FOLLOW = {x: 540, y: BADGE.y + BADGE.d / 2 + 52};

export const Closing: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const {outro, logo} = p.brand ?? {};
  const fps = 30;
  // phase 1 -> 2: crossfade video -> identity image before the outro's own fade (5.35 s), then the emblem settles
  const xA = Math.round(4.9 * fps), xB = xA + 10;
  const mvA = Math.max(xB + 4, endOf(p, S - 1) + 4), mvB = mvA + 24;
  const k = outro ? tw(f, [mvA, mvB], [0, 1], easeOut) : 1;
  const cx = interpolate(k, [0, 1], [EM.x, BADGE.x]), cy = interpolate(k, [0, 1], [EM.y, BADGE.y]);
  const D = interpolate(k, [0, 1], [EM.d, BADGE.d]), size = D / ID.d;
  const idOpacity = outro ? tw(f, [xA, xB], [0, 1]) : fadeIn(f, 0, 14);
  const phase2 = tw(f, [mvA, mvB], [0, 1]);

  const c0 = Math.max(at(p, S), mvA + 12), c1 = at(p, S + 1), c2 = at(p, S + 2), c3 = at(p, S + 3);
  // taps at fixed offsets into the phrase that names each action, so the sfx (project.json, by cue and seconds)
  // land on them: comment +1.33 s, like +0.73 s, subscribe +1.53 s (bell rings from +1.97 s), follow +0.53 s
  const tC = c1 + 40, tL = c2 + 22, tS = c2 + 46, tF = c3 + 16;
  const out = Math.min(p.dur - 6, tF + 40);
  // between taps the hand rests beside the card (R1 right, R2 left) so no label stays covered; it taps the follow
  // pill from below its words (TAP) so they stay readable
  const R1 = {x: 955, y: ROW + 20}, R2 = {x: 115, y: ROW + 20}, TAP = {x: FOLLOW.x + 105, y: FOLLOW.y + 30};
  const path: [number, number, number][] = [[c1 - 8, 1010, 1500], [tC - 2, COMMENT.x, COMMENT.y], [tC + 6, COMMENT.x, COMMENT.y],
    [tC + 18, R1.x, R1.y], [tL - 12, R1.x, R1.y], [tL - 2, LIKE.x, LIKE.y], [tL + 6, LIKE.x, LIKE.y], [tS - 2, SUB.x, SUB.y],
    [tS + 8, SUB.x, SUB.y], [tS + 20, R2.x, R2.y], [tF - 16, R2.x, R2.y], [tF - 2, TAP.x, TAP.y], [tF + 12, TAP.x, TAP.y],
    [out, 1150, 860]];
  const hx = keys(f, path.map(([t, x]) => [t, x] as [number, number]), easeOut);
  const hy = keys(f, path.map(([t, , y]) => [t, y] as [number, number]), easeOut);
  const hs = Math.min(...[tC, tL, tS, tF].map((t) => (Math.abs(f - t) < 3 ? 0.9 : 1)));

  const onC = f >= tC + 2, onL = f >= tL + 2, onS = tw(f, [tS + 1, tS + 13], [0, 1], easeOut), onF = f >= tF + 2;
  const row = fadeIn(f, c0 + 10, 10);
  const pillW = interpolate(onS, [0, 1], [300, 136]);
  const ring = f > tS + 13 ? Math.sin((f - tS - 13) * 0.95) * 24 * Math.exp(-(f - tS - 13) / 22) : 0;
  const waves = f > tS + 13 ? tw(f, [tS + 13, tS + 40], [0, 1]) : 0;
  const lit = tw(f, [tF + 2, tF + 14], [0, 1]);

  const label = (x: number, text: string, color: string, o: number) => (
    <div style={{position: 'absolute', left: x, top: ROW + 86, translate: '-50% 0', opacity: o, fontFamily: FONT.display, fontWeight: 700,
      fontSize: 34, color, direction: 'rtl', whiteSpace: 'nowrap'}}>{text}</div>
  );

  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{opacity: phase2}}><NoirBg grid={false} /></AbsoluteFill>
      <Svg>
        <g opacity={phase2}>
          <Spotlight cx={BADGE.x} cy={BADGE.y} rx={430} ry={400} id="cl" opacity={0.22} />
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
            WebkitMaskImage: 'linear-gradient(180deg, rgba(0,0,0,0) 0px, #000 70px, #000 920px, rgba(0,0,0,0) 990px)'}}>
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

      {/* the official slogan, line by line with the narration */}
      <div style={{position: 'absolute', top: VTOP + VH + 18, width: '100%', textAlign: 'center', direction: 'rtl',
        opacity: 1 - tw(f, [mvA - 4, mvA + 8], [0, 1])}}>
        {BRAND.sloganLines.map((t, i) => (
          <div key={i} style={{fontFamily: FONT.arabic, fontWeight: 700, fontSize: 58, lineHeight: 1.45, color: i === 0 ? C.glow : '#EFE6D6',
            textShadow: '0 2px 14px rgba(0,0,0,0.8)',
            opacity: fadeIn(f, at(p, i) - 2, 8), translate: `0 ${tw(f, [at(p, i) - 2, at(p, i) + 8], [14, 0])}px`}}>{t}</div>
        ))}
      </div>

      {/* phase 2: the one request */}
      <div style={{position: 'absolute', top: Q_TOP, left: SAFE.left, right: SAFE.right - 80, textAlign: 'center', direction: 'rtl',
        fontFamily: FONT.display, fontWeight: 700, fontSize: 74, lineHeight: 1.25, color: C.glow, whiteSpace: 'nowrap',
        opacity: fadeIn(f, c0, 8), translate: `0 ${tw(f, [c0, c0 + 12], [20, 0], easeOut)}px`}}>{T.question}</div>
      <div style={{position: 'absolute', top: Q_TOP + 112, width: '100%', display: 'flex', justifyContent: 'center', opacity: fadeIn(f, c0 + 8, 8)}}>
        <div style={{width: 200, height: 6, borderRadius: 3, background: B.bronzeLit}} />
      </div>

      <Svg>
        <g opacity={row}>
          <rect x={160} y={ROW - 120} width={760} height={300} rx={40} fill="rgba(27,27,25,0.92)" stroke="rgba(197,137,83,0.45)" strokeWidth={3} />
        </g>
        <g transform={`translate(${COMMENT.x},${COMMENT.y}) scale(${pop(f, c0 + 14, 10) * press(f, tC)})`}>
          <circle r={66} fill={onC ? C.ice : C.noir2} stroke={onC ? B.parchment : B.bronze} strokeWidth={5} />
          <BubbleIcon color={onC ? C.ink : B.parchment} />
        </g>
        <g transform={`translate(${LIKE.x},${LIKE.y}) scale(${pop(f, c0 + 10, 10) * press(f, tL)})`}>
          <circle r={66} fill={onL ? B.lamp : C.noir2} stroke={onL ? B.parchment : B.bronze} strokeWidth={5} />
          <g transform={`rotate(${onL ? keys(f, [[tL + 2, -14], [tL + 12, 0]]) : 0})`}><ThumbIcon color={onL ? C.ink : B.parchment} /></g>
        </g>
        <Burst f={f} t={tL + 2} x={LIKE.x} y={LIKE.y} color={B.lamp} />
        <g transform={`translate(${SUB.x},${SUB.y}) scale(${pop(f, c0 + 18, 10) * press(f, tS)})`}>
          <rect x={-pillW / 2} y={-62} width={pillW} height={124} rx={62} fill={onS > 0.5 ? C.noir2 : B.bronzeLit}
            stroke={onS > 0.5 ? B.lamp : B.gold} strokeWidth={5} />
          <g opacity={onS} transform={`rotate(${ring} 0 -40) scale(${0.6 + 0.4 * onS})`}><BellIcon color={B.lamp} /></g>
          {waves > 0 && [-1, 1].map((d) => (
            <path key={d} d={`M ${d * 86} -26 q ${d * 16} 26 0 52`} fill="none" stroke={B.lamp} strokeWidth={6} strokeLinecap="round"
              opacity={(1 - waves) * 0.9} transform={`translate(${d * 14 * waves},0)`} />
          ))}
        </g>
        <Ripple f={f} t={tC} x={COMMENT.x} y={COMMENT.y} />
        <Ripple f={f} t={tL} x={LIKE.x} y={LIKE.y} />
        <Ripple f={f} t={tS} x={SUB.x} y={SUB.y} />
        <Ripple f={f} t={tF} x={TAP.x} y={FOLLOW.y} />
      </Svg>

      {onC && (
        <div style={{position: 'absolute', left: COMMENT.x, top: ROW - 200, translate: '-50% 0', scale: String(pop(f, tC + 2, 10)),
          background: B.parchment, border: `4px solid ${C.ink}`, borderRadius: 26, padding: '14px 30px 18px', display: 'flex', gap: 14,
          direction: 'rtl', alignItems: 'center'}}>
          {[0, 1, 2].map((i) => (
            <div key={i} style={{width: 18, height: 18, borderRadius: 9, background: C.ink,
              opacity: 0.35 + 0.65 * Math.max(0, Math.sin((f - tC) * 0.35 - i * 0.9))}} />
          ))}
        </div>
      )}
      <div style={{position: 'absolute', left: SUB.x, top: ROW - 34, translate: '-50% 0', opacity: row * (1 - onS) * (f >= c0 + 18 ? 1 : 0),
        fontFamily: FONT.display, fontWeight: 700, fontSize: 52, lineHeight: 1, color: C.ink, direction: 'rtl', whiteSpace: 'nowrap'}}>{T.subscribe}</div>
      {label(COMMENT.x, T.comment, onC ? C.ice : C.silver, row)}
      {label(LIKE.x, T.like, onL ? B.lamp : C.silver, row)}
      {label(SUB.x, onS > 0.5 ? T.subscribed : '', B.lamp, onS)}

      {/* follow pill under the emblem, like a channel profile */}
      <div style={{position: 'absolute', left: FOLLOW.x, top: FOLLOW.y, translate: '-50% -50%', opacity: fadeIn(f, c0 + 14, 8),
        scale: String(pop(f, c0 + 14, 10) * press(f, tF)), direction: 'rtl', whiteSpace: 'nowrap',
        background: onF ? B.lamp : 'rgba(27,27,25,0.95)', border: `4px solid ${onF ? B.parchment : B.bronzeLit}`, borderRadius: 50,
        padding: '8px 36px 14px', display: 'flex', alignItems: 'center', gap: 22}}>
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 42, color: onF ? C.ink : B.lamp}}>{onF ? `✓ ${T.followed}` : `+ ${T.follow}`}</span>
        <span style={{width: 3, height: 40, background: onF ? C.ink : B.bronze, opacity: 0.6}} />
        <span style={{fontFamily: FONT.latin, fontWeight: 800, fontSize: 36, color: onF ? C.ink : B.gold, direction: 'ltr'}}>{BRAND.handle}</span>
      </div>

      <Svg>
        <Hand x={hx} y={hy} s={hs} o={tw(f, [c1 - 8, c1], [0, 1]) * (1 - tw(f, [out - 8, out], [0, 1]))} />
      </Svg>
    </AbsoluteFill>
  );
};
