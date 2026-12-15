// AHAF figure: one rig for every person in the channel, drawn in the High-Fidelity Stylized 2D style.
// Real proportions (about 6 heads tall), clothing volumes, a 3/4 face. Joints are angles, so any pose blends
// into any other. Angles in degrees: 0 = limb hanging straight down, + = towards the way the figure faces.
// Likeness of a real person comes from an Outfit built on a visual reference (see docs/visual-references.md).
import React from 'react';
import {random} from 'remotion';
import {C} from '../theme';
import {boil} from '../lib/anim';

export type Pose = {
  lean: number; head: number;
  ls: number; le: number; rs: number; re: number; // back arm, front arm (shoulder, elbow)
  lh: number; lk: number; rh: number; rk: number; // back leg, front leg (hip, knee)
  bob?: number;
};

export type Expr = 'neutral' | 'smile' | 'worried' | 'surprised' | 'thinking' | 'tired' | 'determined' | 'talk';

export type Outfit = {
  body?: string; // jacket or shirt (torso and sleeves)
  sleeve?: string; // sleeve colour if different from body
  pants?: string;
  shirt?: string; // collar / shirt front under a jacket
  shoes?: string;
  jacket?: boolean; // open jacket with lapels over shirt (and tie)
  coat?: boolean; // long coat hem to mid-thigh
  rolled?: boolean; // rolled sleeves: bare forearms
  suspenders?: string;
  tie?: string;
  hat?: 'cap' | 'fedora' | 'none';
  hatColor?: string;
  hatBand?: string;
  hair?: 'slick' | 'short' | 'grey' | 'none';
  hairColor?: string;
  face?: 'round' | 'oval' | 'square';
  ears?: 'big' | 'normal';
  build?: number; // torso width factor
  glasses?: boolean;
  skin?: string;
};

const P = (o: Partial<Pose>): Pose => ({lean: 0, head: 0, ls: -6, le: 8, rs: 6, re: 8, lh: -4, lk: 2, rh: 4, rk: 2, bob: 0, ...o});

export const POSES = {
  stand: P({}),
  relaxed: P({ls: -10, le: 14, rs: 10, re: 16, head: 4}),
  carryShoulder: P({lean: 8, head: 6, ls: 150, le: 40, rs: 160, re: 30, lh: -8, lk: 6, rh: 10, rk: 4}),
  carryFront: P({lean: 6, ls: 40, le: 60, rs: 46, re: 56, lh: -6, lk: 4, rh: 8, rk: 4}),
  point: P({rs: 96, re: -4, ls: -8, le: 10, head: -4}),
  think: P({rs: 62, re: 150, ls: 26, le: 78, head: 8, lean: -2}),
  shrug: P({ls: 48, le: 84, rs: 48, re: 84, head: 8}),
  write: P({lean: 18, head: 20, rs: 55, re: 30, ls: 30, le: 40}),
  watch: P({rs: 70, re: 104, head: 22, ls: -6, le: 10}),
  hips: P({ls: 30, le: -90, rs: 30, re: -90}),
  present: P({rs: 72, re: 18, ls: -6, le: 12, head: -6}),
  leanBack: P({lean: -8, ls: -30, le: 20, rs: -20, re: 30, lh: -6, rh: 12, head: -8}),
  sigh: P({lean: 6, head: 18, ls: -4, le: 6, rs: 2, re: 6}),
  wave: P({rs: 150, re: 20, head: -6}),
};

export const mix = (a: Pose, b: Pose, t: number): Pose => {
  const o = {} as Pose;
  (Object.keys(a) as (keyof Pose)[]).forEach((k) => {
    o[k] = (a[k] ?? 0) + ((b[k] ?? 0) - (a[k] ?? 0)) * t;
  });
  return o;
};

/** Pose at frame f from keyed poses [[frame, pose], ...] (smooth blend between keys). */
export const posesAt = (f: number, k: [number, Pose][]): Pose => {
  if (f <= k[0][0]) return k[0][1];
  for (let i = 1; i < k.length; i++) {
    if (f <= k[i][0]) {
      const t = (f - k[i - 1][0]) / Math.max(1, k[i][0] - k[i - 1][0]);
      return mix(k[i - 1][1], k[i][1], t * t * (3 - 2 * t));
    }
  }
  return k[k.length - 1][1];
};

/** Walk cycle; phase in cycles (1 = two steps). */
export const walk = (phase: number, carry?: Pose): Pose => {
  const s = Math.sin(phase * Math.PI * 2);
  const c = Math.cos(phase * Math.PI * 2);
  const legs = {lh: -24 * s, lk: 8 + 24 * Math.max(0, -c), rh: 24 * s, rk: 8 + 24 * Math.max(0, c), bob: -4 * Math.abs(c)};
  if (carry) return {...carry, ...legs};
  return P({...legs, ls: 18 * s, le: 14, rs: -18 * s, re: 14, lean: 4});
};

const rad = (d: number) => (d * Math.PI) / 180;
const dir = (a: number) => [Math.sin(rad(a)), Math.cos(rad(a))] as const;
/** Darken (k < 1) or lighten (k > 1) a #RRGGBB colour. */
export const shade = (hex: string, k: number) => {
  const n = parseInt(hex.slice(1, 7), 16);
  const ch = (v: number) => Math.max(0, Math.min(255, Math.round(v * k)));
  return `rgb(${ch((n >> 16) & 255)},${ch((n >> 8) & 255)},${ch(n & 255)})`;
};

// Proportions at scale 1 (px): about 340 px from sole to crown.
const TH = 84, SH = 82, T = 106, U = 64, F = 60, NECK = 14, HEADC = 42;
const LW = 3.6; // outline weight

type Props = {
  f: number; x: number; y: number; scale?: number; pose: Pose; facing?: 1 | -1;
  expr?: Expr; look?: number; outfit?: Outfit; seed?: string; ink?: string; shadow?: boolean;
  hold?: React.ReactNode; // drawn at the front hand
  holdBack?: React.ReactNode; // drawn at the back hand
};

export const Figure: React.FC<Props> = ({
  f, x, y, scale = 1, pose, facing = 1, expr = 'neutral', look = 0, outfit = {}, seed = 'fig', ink = C.ink, shadow = true, hold, holdBack,
}) => {
  const j = boil(f, seed, 0.6);
  const o = outfit;
  const b = o.build ?? 1;
  const skin = o.skin ?? '#E8C09A';
  const body = o.body ?? '#6F7F86';
  const sleeve = o.sleeve ?? body;
  const pants = o.pants ?? '#3B3F46';
  const shirt = o.shirt ?? '#F1ECE2';
  const shoes = o.shoes ?? '#2A2420';

  // legs
  const [ldx, ldy] = dir(pose.lh); const [rdx, rdy] = dir(pose.rh);
  const kneeL = [-4 + TH * ldx, TH * ldy]; const kneeR = [4 + TH * rdx, TH * rdy];
  const [lsx, lsy] = dir(pose.lh - pose.lk); const [rsx, rsy] = dir(pose.rh - pose.rk);
  const ankL = [kneeL[0] + SH * lsx, kneeL[1] + SH * lsy];
  const ankR = [kneeR[0] + SH * rsx, kneeR[1] + SH * rsy];
  const ground = Math.max(ankL[1], ankR[1]) + 9;
  const oy = -ground + (pose.bob ?? 0);
  // torso, shoulders, head
  const sl = Math.sin(rad(pose.lean)), cl = Math.cos(rad(pose.lean));
  const neck = [T * sl, -T * cl];
  const shoulder = (dx: number) => [neck[0] + dx * cl - 17 * sl, neck[1] + dx * sl + 17 * cl];
  const shB = shoulder(-7 * b), shF = shoulder(6 * b);
  const ha = pose.lean + pose.head;
  const head = [neck[0] + HEADC * Math.sin(rad(ha)), neck[1] - HEADC * Math.cos(rad(ha))];
  const arm = (sh: number[], s: number, e: number) => {
    const [ux, uy] = dir(s); const el = [sh[0] + U * ux, sh[1] + U * uy];
    const [fx, fy] = dir(s + e); return {el, hand: [el[0] + F * fx, el[1] + F * fy], fa: s + e};
  };
  const aB = arm(shB, pose.ls, pose.le);
  const aF = arm(shF, pose.rs, pose.re);

  const pts = (p: number[][]) => p.map((q) => q.join(',')).join(' ');
  /** Outlined two-segment limb: all outlines first, then fills, so the joint has no seam. */
  const limb = (p: number[][], w: [number, number], c: [string, string], key: string) => (
    <g key={key}>
      <polyline points={pts([p[0], p[1]])} fill="none" stroke={ink} strokeWidth={w[0] + LW * 2} strokeLinecap="round" />
      <polyline points={pts([p[1], p[2]])} fill="none" stroke={ink} strokeWidth={w[1] + LW * 2} strokeLinecap="round" />
      <polyline points={pts([p[0], p[1]])} fill="none" stroke={c[0]} strokeWidth={w[0]} strokeLinecap="round" />
      <polyline points={pts([p[1], p[2]])} fill="none" stroke={c[1]} strokeWidth={w[1]} strokeLinecap="round" />
    </g>
  );
  const shoe = (a: number[], back: boolean) => (
    <path transform={`translate(${a[0]},${a[1]})`} d="M -10 -7 C -9 -11 6 -12 14 -8 C 26 -6 31 -1 30 5 L 30 9 L -10 9 Z"
      fill={back ? shade(shoes, 0.8) : shoes} stroke={ink} strokeWidth={LW} strokeLinejoin="round" />
  );
  const hand = (a: {hand: number[]; fa: number}, back: boolean) => (
    <ellipse cx={a.hand[0]} cy={a.hand[1]} rx={7.6} ry={9.4} transform={`rotate(${-a.fa} ${a.hand[0]} ${a.hand[1]})`}
      fill={back ? shade(skin, 0.86) : skin} stroke={ink} strokeWidth={LW * 0.85} />
  );
  const armColors = (back: boolean): [string, string] => {
    const k = back ? 0.8 : 1;
    return [shade(sleeve, k), o.rolled ? shade(skin, back ? 0.86 : 1) : shade(sleeve, k)];
  };
  const cuff = (a: {el: number[]; hand: number[]}) => {
    if (o.rolled || !o.jacket) return null;
    const t = 0.86, cx = a.el[0] + (a.hand[0] - a.el[0]) * t, cy = a.el[1] + (a.hand[1] - a.el[1]) * t;
    return <line x1={cx} y1={cy} x2={a.el[0] + (a.hand[0] - a.el[0]) * 0.93} y2={a.el[1] + (a.hand[1] - a.el[1]) * 0.93}
      stroke={shirt} strokeWidth={12} strokeLinecap="butt" />;
  };

  // blink every ~3 s, 3 frames long, offset per figure
  const per = 80 + Math.floor(random(seed + 'blink') * 30);
  const blink = (f + Math.floor(random(seed) * per)) % per < 3;

  // ---------------------------------------------------------------- head (origin = head centre, facing +x)
  const faceShape = {
    oval: 'M -4 -30 C 14 -31 22 -18 22 -4 C 23 10 18 22 7 27 C -4 30 -12 25 -16 19 C -24 11 -25 -8 -22 -16 C -19 -26 -12 -30 -4 -30 Z',
    round: 'M -4 -30 C 15 -31 24 -18 24 -4 C 25 11 19 23 8 26 C -5 29 -14 25 -19 18 C -26 9 -26 -10 -22 -18 C -18 -27 -12 -30 -4 -30 Z',
    square: 'M -4 -30 C 14 -31 22 -18 22 -4 L 22 14 C 20 22 14 26 6 27 L -10 25 C -18 21 -24 10 -23 -8 C -21 -24 -12 -30 -4 -30 Z',
  }[o.face ?? 'oval'];
  const big = o.ears === 'big';
  const hairColor = o.hairColor ?? (o.hair === 'grey' ? '#A7A39B' : '#2B2420');
  const hairPath = {
    slick: 'M 21 -15 C 21 -29 4 -36 -9 -32 C -22 -28 -27 -13 -24 3 L -14 4 C -15 -6 -12 -14 -6 -18 C 2 -22 13 -20 21 -15 Z',
    short: 'M 20 -17 C 18 -30 2 -35 -10 -31 C -22 -27 -26 -12 -23 2 L -14 3 C -15 -8 -10 -16 -2 -19 C 6 -21 14 -20 20 -17 Z',
    grey: 'M 10 -26 C 2 -31 -10 -31 -18 -24 C -25 -16 -26 -4 -23 4 L -14 5 C -16 -6 -12 -14 -4 -19 C 0 -21 6 -22 10 -26 Z',
  };
  const lx = look * 2;
  const brow: Record<Expr, [number, number]> = {
    neutral: [0, 0], smile: [-1.5, -1.5], worried: [4, -4], surprised: [-4, -4], thinking: [-4, 2], tired: [2, 2],
    determined: [-3, 4], talk: [-1, -1],
  };
  const [b1, b2] = brow[expr];
  const talkOpen = expr === 'talk' ? 1.5 + 3.5 * Math.abs(Math.sin(f * 0.9)) : 0;
  const mouth = () => {
    switch (expr) {
      case 'smile': return <path d="M 6 11 Q 14 22 22 10 Q 14 14 6 11 Z" fill="#FBF6EC" stroke={ink} strokeWidth={2.6} strokeLinejoin="round" />;
      case 'surprised': return <ellipse cx={14} cy={15} rx={3.4} ry={4.8} fill="#3A1F1A" stroke={ink} strokeWidth={2} />;
      case 'talk': return <ellipse cx={14} cy={14} rx={4.4} ry={talkOpen} fill="#3A1F1A" />;
      case 'worried': return <path d="M 8 17 Q 14 12 20 16" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />;
      case 'thinking': return <path d="M 9 16 Q 14 15 20 12" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />;
      case 'tired': return <path d="M 8 16 Q 14 14 20 16" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />;
      case 'determined': return <path d="M 8 15 L 20 14" fill="none" stroke={ink} strokeWidth={2.8} strokeLinecap="round" />;
      default: return <path d="M 9 15 Q 14 16.5 20 14" fill="none" stroke={ink} strokeWidth={2.6} strokeLinecap="round" />;
    }
  };
  const eye = (ex: number, near: boolean) => (blink || expr === 'tired'
    ? <path d={`M ${ex - 3.5} -3 Q ${ex} ${expr === 'tired' ? -1 : -1.5} ${ex + 3.5} -3`} stroke={ink} strokeWidth={2.4} fill="none" strokeLinecap="round" />
    : <ellipse cx={ex + lx} cy={-4} rx={near ? 2.7 : 2.2} ry={near ? 3.6 : 3.3} fill="#1E1916" />);
  const hat = () => {
    const hc = o.hatColor ?? '#4B4A45';
    if (o.hat === 'cap') return (
      <g stroke={ink} strokeWidth={LW} strokeLinejoin="round">
        <path d="M -24 -13 C -27 -30 -10 -39 7 -37 C 19 -36 25 -28 24 -20 L 38 -16 C 37 -12 30 -11 22 -12 L -23 -9 Z" fill={hc} />
        <path d="M -2 -36 C 4 -28 14 -24 24 -20" fill="none" strokeWidth={1.8} opacity={0.6} />
      </g>
    );
    if (o.hat === 'fedora') return (
      <g stroke={ink} strokeWidth={LW} strokeLinejoin="round">
        <path d="M -20 -19 C -22 -32 -18 -43 -8 -46 Q 0 -41 7 -46 C 17 -44 21 -32 21 -19 Z" fill={hc} />
        <path d="M -20.6 -27 L 21.4 -27 L 21.6 -19 L -20.8 -19 Z" fill={o.hatBand ?? '#1F1C1A'} strokeWidth={2.2} />
        <path d="M -33 -18 C -20 -24 20 -25 36 -18 C 38 -14 32 -12 27 -14 C 10 -19 -14 -19 -28 -12 C -34 -12 -36 -16 -33 -18 Z" fill={hc} />
        <path d="M -6 -45 Q -2 -36 2 -45" fill="none" strokeWidth={1.8} opacity={0.6} />
      </g>
    );
    return null;
  };
  const headT = `translate(${head[0]},${head[1]}) rotate(${ha * 0.6})`;
  const neckNode = (
    <path transform={headT} d="M -10 14 L -9 44 L 9 44 L 8 18 Z" fill={shade(skin, 0.86)} stroke={ink} strokeWidth={LW} strokeLinejoin="round" />
  );
  const headNode = (
    <g transform={headT}>
      {/* ear behind the face line */}
      <path d={faceShape} fill={skin} stroke={ink} strokeWidth={LW} strokeLinejoin="round" />
      <ellipse cx={-12} cy={3} rx={big ? 6.4 : 5} ry={big ? 10.5 : 8.4} fill={shade(skin, 0.95)} stroke={ink} strokeWidth={LW * 0.8} />
      <path d={`M -13 ${big ? -3 : -2} Q -9 3 -13 ${big ? 8 : 6}`} fill="none" stroke={ink} strokeWidth={1.6} opacity={0.55} />
      {o.hair && o.hair !== 'none' && <path d={hairPath[o.hair]} fill={hairColor} stroke={ink} strokeWidth={LW * 0.85} strokeLinejoin="round" />}
      {/* nose */}
      <path d="M 20 -7 Q 22 1 28 7 Q 26 11 19 10" fill={skin} stroke={ink} strokeWidth={LW * 0.8} strokeLinejoin="round" strokeLinecap="round" />
      <ellipse cx={8} cy={8} rx={5.4} ry={3.4} fill="#C9553F" opacity={0.18} />
      {eye(8, true)}{eye(19, false)}
      <line x1={3} y1={-12 + b1} x2={12} y2={-13 - b1 * 0.3} stroke={hairColor === '#A7A39B' ? '#6E6A63' : ink} strokeWidth={2.8} strokeLinecap="round" />
      <line x1={16} y1={-13 - b2 * 0.3} x2={22} y2={-12 + b2} stroke={hairColor === '#A7A39B' ? '#6E6A63' : ink} strokeWidth={2.4} strokeLinecap="round" />
      {mouth()}
      {o.glasses && (
        <g fill="none" stroke={ink} strokeWidth={2.2}>
          <circle cx={8} cy={-4} r={6} /><ellipse cx={19.5} cy={-4} rx={4} ry={5.6} />
          <line x1={14} y1={-5} x2={15.5} y2={-5} /><line x1={2} y1={-5} x2={-6} y2={-3} />
        </g>
      )}
      {hat()}
    </g>
  );

  // ---------------------------------------------------------------- torso (local: hip at 0,0, up = -y, facing +x)
  const w0 = 23 * b, w1 = 30 * b;
  const torsoPath = `M ${-w0} 4 C ${-w0 - 3} -40 ${-w1 - 2} -76 ${-w1} ${-T + 16} Q ${-w1 + 2} ${-T} -10 ${-T - 2} L 10 ${-T - 2} `
    + `Q ${w1} ${-T} ${w1} ${-T + 16} C ${w1 + 3} -76 ${w0 + 3} -40 ${w0} 4 Z`;
  const shadowPath = `M ${-w0} 4 C ${-w0 - 3} -40 ${-w1 - 2} -76 ${-w1} ${-T + 16} Q ${-w1 + 2} ${-T} -10 ${-T - 2} L -4 ${-T + 26} L -7 4 Z`;
  const torso = (
    <g transform={`rotate(${pose.lean})`}>
      {(o.coat || o.jacket) && (
        <path d={o.coat ? `M ${-w0 - 1} -6 L ${-w0 - 7} 66 Q 0 72 ${w0 + 6} 66 L ${w0 + 1} -6 Z` : `M ${-w0 - 1} -6 L ${-w0 - 3} 18 Q 0 22 ${w0 + 3} 18 L ${w0 + 1} -6 Z`}
          fill={shade(body, 0.92)} stroke={ink} strokeWidth={LW} strokeLinejoin="round" />
      )}
      <path d={torsoPath} fill={body} stroke={ink} strokeWidth={LW} strokeLinejoin="round" />
      <path d={shadowPath} fill="#000" opacity={0.14} />
      {o.jacket ? (
        <g strokeLinejoin="round">
          <path d={`M -9 ${-T - 1} L 2 ${-T + 44} L 12 ${-T - 1} Z`} fill={shirt} stroke={ink} strokeWidth={LW * 0.8} />
          {o.tie && <path d={`M 1 ${-T + 2} l -4 8 l 4 32 l 4 -32 z`} fill={o.tie} stroke={ink} strokeWidth={2.2} />}
          <path d={`M -10 ${-T} L -2 ${-T + 24} L 2 ${-T + 46} M 13 ${-T} L 8 ${-T + 22} L 3 ${-T + 46}`} fill="none" stroke={ink} strokeWidth={2.4} />
          <circle cx={4} cy={-T + 60} r={2.6} fill={ink} /><circle cx={4} cy={-T + 80} r={2.6} fill={ink} />
          <path d={`M 10 ${-T + 70} l 12 0`} stroke={ink} strokeWidth={2} opacity={0.55} />
        </g>
      ) : (
        <g>
          <path d={`M -9 ${-T - 1} L 1 ${-T + 12} L 12 ${-T - 1}`} fill={shade(body, 1.08)} stroke={ink} strokeWidth={2.6} strokeLinejoin="round" />
          <line x1={2} y1={-T + 12} x2={3} y2={-8} stroke={ink} strokeWidth={2} opacity={0.5} />
          {o.tie && <path d={`M 1 ${-T + 6} l -4 7 l 4 30 l 4 -30 z`} fill={o.tie} stroke={ink} strokeWidth={2.2} />}
          <rect x={8} y={-T + 26} width={13} height={14} rx={2} fill="none" stroke={ink} strokeWidth={1.8} opacity={0.5} />
        </g>
      )}
      {o.suspenders && (
        <g stroke={o.suspenders} strokeWidth={5}>
          <line x1={-14 * b} y1={-T + 2} x2={-10 * b} y2={-6} /><line x1={16 * b} y1={-T + 2} x2={12 * b} y2={-6} />
        </g>
      )}
      {!o.coat && !o.jacket && <path d={`M ${-w0 - 1} -8 L ${w0 + 1} -8`} stroke={ink} strokeWidth={5} />}
    </g>
  );

  return (
    <g transform={`translate(${x + j.x},${y + j.y}) scale(${facing * scale},${scale})`}>
      {shadow && <ellipse cx={8} cy={0} rx={62} ry={9} fill="#000" opacity={0.16} />}
      <g transform={`translate(0,${oy})`}>
        {/* back leg and back arm, a shade darker */}
        {limb([[-4, 0], kneeL, ankL], [27, 22], [shade(pants, 0.8), shade(pants, 0.8)], 'lb')}
        {shoe(ankL, true)}
        {limb([shB, aB.el, aB.hand], [19, 16], armColors(true), 'ab')}
        {hand(aB, true)}
        {holdBack && <g transform={`translate(${aB.hand[0]},${aB.hand[1]})`}>{holdBack}</g>}
        {/* pelvis + front leg */}
        <ellipse cx={0} cy={2} rx={w0 - 2} ry={15} fill={pants} stroke={ink} strokeWidth={LW} />
        {limb([[4, 0], kneeR, ankR], [27, 22], [pants, pants], 'lf')}
        <ellipse cx={4} cy={2} rx={13} ry={13} fill={pants} />
        {shoe(ankR, false)}
        {neckNode}
        {torso}
        {headNode}
        {/* front arm */}
        {limb([shF, aF.el, aF.hand], [19, 16], armColors(false), 'af')}
        {cuff(aF)}
        {hand(aF, false)}
        {hold && <g transform={`translate(${aF.hand[0]},${aF.hand[1]})`}>{hold}</g>}
      </g>
    </g>
  );
};

// The cast of video 1, kept in the library for later episodes. Real people: see docs/visual-references.md.
export const CAST: Record<string, Outfit> = {
  dockworker: {body: '#6E7F86', pants: '#3E3A33', hat: 'cap', hatColor: '#3E3A33', rolled: true, suspenders: '#2F2A24', skin: '#D9A884'},
  dockworker2: {body: '#8A6E4B', pants: '#2F3B40', hat: 'cap', hatColor: '#2F3B40', rolled: true, skin: '#B98462', face: 'square'},
  dockworker3: {body: '#55704F', pants: '#463D32', hair: 'short', rolled: true, suspenders: '#2A2622', skin: '#E6BE98'},
  // Malcom McLean. Traits from the 1957 Port Newark photograph (Maersk Line, CC BY-SA 2.0), used as reference only:
  // round face, broad smile, prominent ears, fedora with a dark band, dark coat over a white shirt.
  mclean1937: {body: '#7A5638', pants: '#3C3A36', hat: 'cap', hatColor: '#3B3631', hair: 'slick', face: 'round', ears: 'big'}, // young trucker
  mclean1955: {body: '#2F3A48', pants: '#2B3440', jacket: true, tie: '#8E2F24', hat: 'fedora', hatColor: '#5A5248', hair: 'slick', face: 'round', ears: 'big', build: 1.06},
  mclean1960s: {body: '#353D48', pants: '#2C333C', jacket: true, tie: '#B27A2A', hat: 'fedora', hatColor: '#4E4840', hair: 'slick', face: 'round', ears: 'big', build: 1.1},
  // Keith Tantlinger: no verified likeness reference was reachable; drawn as a period engineer, named by the label.
  // generic present-day roles (no real person): EP.001
  executive: {body: '#55687C', pants: '#2F3742', jacket: true, tie: '#A1734B', hair: 'short', hairColor: '#2B2420', face: 'oval', skin: '#C99A78'},
  shopper: {body: '#7C5A44', pants: '#39404A', hair: 'short', hairColor: '#3A2B22', face: 'round', skin: '#DDB08A'},
  engineer: {body: '#ECE6D8', pants: '#3E4652', tie: '#2C5D6E', hair: 'short', glasses: true, face: 'oval', skin: '#EBC7A3'},
};
