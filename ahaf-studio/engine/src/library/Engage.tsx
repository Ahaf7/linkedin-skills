// The one closing request of every NFQ video (founder, 2026-12-16): a question card, then a hand taps
// comment (it lights up and a typing bubble opens), like (it changes colour with a small burst), subscribe
// (the pill turns into a ringing bell) and follow (it turns to "followed"). Words come from BRAND.cta; taps
// follow the narration cues: 0 question, 1 comments, 2 like + subscribe, 3 follow.
// Generic icons only: no platform logo or platform UI is copied.
import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {BRAND} from '../brand';
import {C, FONT, SAFE} from '../theme';
import {easeOut, fadeIn, keys, pop, tw} from '../lib/anim';
import {NoirBg, Svg} from './Stage';
import {Spotlight} from './Harbor';
import {at, SceneProps} from '../scenes/types';

const B = BRAND.color;
const T = BRAND.cta;
const TOP = SAFE.top + 20;
const ROW = 730; // button row centre (card 610–910, labels end ~860, follow line from 930; the hand stays above the captions)
const LIKE = {x: 800, y: ROW}, COMMENT = {x: 620, y: ROW}, SUB = {x: 350, y: ROW}, FOLLOW = {x: 540, y: 1060};

/** Pressed buttons sink for a moment: 1 → 0.9 → 1 around the tap frame. */
export const press = (f: number, t: number) => keys(f, [[t - 2, 1], [t + 2, 0.9], [t + 8, 1.04], [t + 12, 1]]);

export const Ripple: React.FC<{f: number; t: number; x: number; y: number; color?: string}> = ({f, t, x, y, color = B.parchment}) =>
  f >= t && f < t + 16 ? (
    <circle cx={x} cy={y} r={tw(f, [t, t + 16], [20, 110], easeOut)} fill="none" stroke={color} strokeWidth={tw(f, [t, t + 16], [8, 1])}
      opacity={tw(f, [t, t + 16], [0.7, 0])} />
  ) : null;

export const Burst: React.FC<{f: number; t: number; x: number; y: number; color: string}> = ({f, t, x, y, color}) => {
  if (f < t || f > t + 18) return null;
  const k = tw(f, [t, t + 18], [0, 1], easeOut);
  return (
    <g transform={`translate(${x},${y})`} opacity={1 - k}>
      {Array.from({length: 10}).map((_, i) => {
        const a = (i / 10) * Math.PI * 2 + 0.3, r0 = 74 + 30 * k, r1 = r0 + 26 * (1 - k * 0.6);
        return <line key={i} x1={Math.cos(a) * r0} y1={Math.sin(a) * r0} x2={Math.cos(a) * r1} y2={Math.sin(a) * r1}
          stroke={color} strokeWidth={7} strokeLinecap="round" />;
      })}
    </g>
  );
};

export const ThumbIcon: React.FC<{color: string}> = ({color}) => (
  <path d="M -30 -4 h 14 v 38 h -14 z M -10 -4 l 15 -30 c 9 -2 14 5 11 14 l -4 12 h 24 c 7 0 11 7 9 13 l -9 24 c -2 4 -6 7 -11 7 h -35 z"
    fill={color} />
);
export const BubbleIcon: React.FC<{color: string}> = ({color}) => (
  <path d="M -34 -28 h 68 a 9 9 0 0 1 9 9 v 36 a 9 9 0 0 1 -9 9 h -36 l -20 17 v -17 h -12 a 9 9 0 0 1 -9 -9 v -36 a 9 9 0 0 1 9 -9 z" fill={color} />
);
export const BellIcon: React.FC<{color: string}> = ({color}) => (
  <g fill={color}>
    <path d="M 0 -38 c 20 0 31 15 31 33 v 19 l 9 11 h -80 l 9 -11 v -19 c 0 -18 11 -33 31 -33 z" />
    <circle cx={0} cy={-40} r={6} />
    <path d="M -10 30 a 10 10 0 0 0 20 0 z" />
  </g>
);

/** Pointing hand, fingertip at (0,0). Generic drawn hand in the channel palette. */
export const Hand: React.FC<{x: number; y: number; s: number; o: number}> = ({x, y, s, o}) => {
  const skin = '#E8C9A6', line = C.ink;
  const body = (fill: string, stroke: string, sw: number) => (
    <g fill={fill} stroke={stroke} strokeWidth={sw} strokeLinejoin="round">
      <rect x={14} y={60} width={26} height={46} rx={13} />
      <rect x={36} y={66} width={25} height={44} rx={12} />
      <rect x={57} y={74} width={22} height={38} rx={11} />
      <rect x={-52} y={92} width={30} height={62} rx={15} transform="rotate(-40 -37 123)" />
      <path d="M -18 76 Q -18 62 -4 62 L 66 72 Q 84 76 82 104 L 78 150 Q 76 172 54 174 L 2 174 Q -24 172 -28 148 L -30 112 Z" />
      <rect x={-17} y={0} width={34} height={104} rx={17} />
      <rect x={-12} y={170} width={84} height={40} rx={9} fill={stroke === 'none' ? fill : B.bronze} />
    </g>
  );
  return (
    <g transform={`translate(${x},${y}) rotate(-18) scale(${s})`} opacity={o}>
      <g transform="translate(10,14)">{body('rgba(0,0,0,0.38)', 'none', 0)}</g>
      {body(skin, line, 5)}
      <path d="M -6 18 Q 0 14 6 18" stroke="rgba(27,26,23,0.45)" strokeWidth={3} fill="none" />
    </g>
  );
};

export const EngageCta: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3);
  // tap frames, inside the phrase that names each action
  // fixed offsets so the sfx (project.json, by cue and seconds) land on the taps: comment +1.33 s, like +0.73 s,
  // subscribe +1.53 s (bell rings from +1.97 s), follow +0.53 s
  const tC = c1 + 40;
  const tL = c2 + 22;
  const tS = c2 + 46;
  const tF = c3 + 16;
  const out = Math.min(p.dur - 6, tF + 40);
  const hx = keys(f, [[c1 - 8, 1010], [tC - 2, COMMENT.x], [c2 - 2, COMMENT.x], [tL - 2, LIKE.x], [tL + 6, LIKE.x], [tS - 2, SUB.x],
    [c3 - 2, SUB.x + 40], [tF - 2, FOLLOW.x + 150], [tF + 14, FOLLOW.x + 150], [out, 1060]], easeOut);
  const hy = keys(f, [[c1 - 8, 1500], [tC - 2, COMMENT.y], [c2 - 2, COMMENT.y + 40], [tL - 2, LIKE.y], [tL + 6, LIKE.y], [tS - 2, SUB.y],
    [c3 - 2, SUB.y + 60], [tF - 2, FOLLOW.y - 12], [tF + 14, FOLLOW.y - 12], [out, 1560]], easeOut);
  const hs = Math.min(...[tC, tL, tS, tF].map((t) => (Math.abs(f - t) < 3 ? 0.9 : 1)));

  const onC = f >= tC + 2, onL = f >= tL + 2, onS = tw(f, [tS + 1, tS + 13], [0, 1], easeOut), onF = f >= tF + 2;
  const row = fadeIn(f, c0 + 10, 10);
  // subscribe pill → bell: width shrinks to a circle, colour flips, then the bell rings (damped swing)
  const pillW = interpolate(onS, [0, 1], [300, 136]);
  const ring = f > tS + 13 ? Math.sin((f - tS - 13) * 0.95) * 24 * Math.exp(-(f - tS - 13) / 22) : 0;
  const waves = f > tS + 13 ? tw(f, [tS + 13, tS + 40], [0, 1]) : 0;

  const label = (x: number, text: string, color: string, o: number) => (
    <div style={{position: 'absolute', left: x, top: ROW + 86, translate: '-50% 0', opacity: o, fontFamily: FONT.display, fontWeight: 700,
      fontSize: 34, color, direction: 'rtl', whiteSpace: 'nowrap'}}>{text}</div>
  );

  return (
    <AbsoluteFill>
      <NoirBg grid={false} />
      <Svg>
        <Spotlight cx={540} cy={760} rx={520} ry={420} id="eg" opacity={0.2} />
        {/* action card */}
        <g opacity={row}>
          <rect x={160} y={ROW - 120} width={760} height={300} rx={40} fill="rgba(27,27,25,0.92)" stroke="rgba(197,137,83,0.45)" strokeWidth={3} />
        </g>
        {/* comment */}
        <g transform={`translate(${COMMENT.x},${COMMENT.y}) scale(${pop(f, c0 + 12, 10) * press(f, tC)})`}>
          <circle r={66} fill={onC ? C.ice : C.noir2} stroke={onC ? B.parchment : B.bronze} strokeWidth={5} />
          <BubbleIcon color={onC ? C.ink : B.parchment} />
        </g>
        {/* like */}
        <g transform={`translate(${LIKE.x},${LIKE.y}) scale(${pop(f, c0 + 8, 10) * press(f, tL)})`}>
          <circle r={66} fill={onL ? B.lamp : C.noir2} stroke={onL ? B.parchment : B.bronze} strokeWidth={5} />
          <g transform={`rotate(${onL ? keys(f, [[tL + 2, -14], [tL + 12, 0]]) : 0})`}><ThumbIcon color={onL ? C.ink : B.parchment} /></g>
        </g>
        <Burst f={f} t={tL + 2} x={LIKE.x} y={LIKE.y} color={B.lamp} />
        {/* subscribe → bell */}
        <g transform={`translate(${SUB.x},${SUB.y}) scale(${pop(f, c0 + 16, 10) * press(f, tS)})`}>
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
        <Ripple f={f} t={tF} x={FOLLOW.x} y={FOLLOW.y} />
      </Svg>

      {/* question */}
      <div style={{position: 'absolute', top: TOP + 10, left: SAFE.left, right: SAFE.right - 80, textAlign: 'center', direction: 'rtl',
        fontFamily: FONT.display, fontWeight: 700, fontSize: 104, lineHeight: 1.25, color: C.glow,
        opacity: fadeIn(f, c0, 8), translate: `0 ${tw(f, [c0, c0 + 12], [24, 0], easeOut)}px`}}>
        {T.question.split(' ').slice(0, 2).join(' ')}<br />{T.question.split(' ').slice(2).join(' ')}</div>
      <div style={{position: 'absolute', top: TOP + 300, width: '100%', display: 'flex', justifyContent: 'center',
        opacity: fadeIn(f, c0 + 8, 8)}}>
        <div style={{width: 220, height: 6, borderRadius: 3, background: B.bronzeLit}} />
      </div>

      {/* typing bubble above the comment button */}
      {onC && (
        <div style={{position: 'absolute', left: COMMENT.x, top: ROW - 210, translate: '-50% 0', scale: String(pop(f, tC + 2, 10)),
          background: B.parchment, border: `4px solid ${C.ink}`, borderRadius: 26, padding: '14px 30px 18px', display: 'flex', gap: 14,
          direction: 'rtl', alignItems: 'center'}}>
          {[0, 1, 2].map((i) => (
            <div key={i} style={{width: 18, height: 18, borderRadius: 9, background: C.ink,
              opacity: 0.35 + 0.65 * Math.max(0, Math.sin((f - tC) * 0.35 - i * 0.9))}} />
          ))}
        </div>
      )}

      {/* subscribe word inside the pill, before it turns into the bell */}
      <div style={{position: 'absolute', left: SUB.x, top: ROW - 34, translate: '-50% 0', opacity: row * (1 - onS) * (f >= c0 + 16 ? 1 : 0),
        fontFamily: FONT.display, fontWeight: 700, fontSize: 52, lineHeight: 1, color: C.ink, direction: 'rtl', whiteSpace: 'nowrap'}}>{T.subscribe}</div>

      {label(COMMENT.x, T.comment, onC ? C.ice : C.silver, row)}
      {label(LIKE.x, T.like, onL ? B.lamp : C.silver, row)}
      {label(SUB.x, onS > 0.5 ? T.subscribed : '', B.lamp, onS)}

      {/* follow: the brand name and a follow pill that turns to "followed" */}
      <div style={{position: 'absolute', top: FOLLOW.y - 130, width: '100%', textAlign: 'center', opacity: fadeIn(f, c3, 8),
        fontFamily: FONT.display, fontWeight: 700, fontSize: 40, color: C.silver, direction: 'rtl'}}>{T.followLine}</div>
      <div style={{position: 'absolute', left: FOLLOW.x, top: FOLLOW.y - 50, translate: '-50% 0', opacity: fadeIn(f, c3 + 2, 8),
        scale: String(press(f, tF)), display: 'flex', alignItems: 'center', gap: 20, direction: 'rtl',
        background: onF ? B.lamp : 'rgba(27,27,25,0.95)', border: `4px solid ${onF ? B.parchment : B.bronzeLit}`, borderRadius: 50,
        padding: '10px 34px 14px'}}>
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 44, color: onF ? C.ink : B.lamp}}>{BRAND.name.ar}</span>
        <span style={{fontFamily: FONT.latin, fontWeight: 800, fontSize: 34, color: onF ? C.ink : B.gold, direction: 'ltr'}}>{BRAND.name.en}</span>
        <span style={{width: 3, height: 40, background: onF ? C.ink : B.bronze, opacity: 0.6}} />
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 38, color: onF ? C.ink : C.paper, whiteSpace: 'nowrap'}}>
          {onF ? `✓ ${T.followed}` : `+ ${T.follow}`}</span>
      </div>

      <Svg>
        <Hand x={hx} y={hy} s={hs} o={tw(f, [c1 - 8, c1], [0, 1]) * (1 - tw(f, [out - 8, out], [0, 1]))} />
      </Svg>
    </AbsoluteFill>
  );
};
