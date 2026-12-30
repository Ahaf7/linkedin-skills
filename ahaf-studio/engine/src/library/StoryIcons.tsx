// Story icons: one drawn picture per spoken idea, with one small living motion each. Ivory line, dark body; red only for the
// threat, gold only for the key idea. Box is 200 x 200 around the origin. Every icon lands in 4 frames and pairs with one sound.
import React from 'react';
import {C, FONT} from '../theme';
import {easeOut, tw} from '../lib/anim';
import {Svg} from './Stage';

const RED = '#D22A1E', BODY = '#101A21';
export type IconName = 'missile' | 'missileOff' | 'speech' | 'ask' | 'calendar' | 'cap' | 'board' | 'handset' | 'radar' | 'staff' | 'chip' | 'tape'
  | 'gear' | 'trefoil' | 'bellOff' | 'scales' | 'sweep' | 'eye' | 'eyeOff' | 'sunCloud' | 'yes' | 'no';
const L = {fill: BODY, stroke: C.ivory, strokeWidth: 9, strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const};
const slash = (f: number, color = C.ivory) => {
  const k = tw(f, [5, 10], [0, 1], easeOut);
  return k > 0 ? <><path d={`M -88 88 L ${-88 + 176 * k} ${88 - 176 * k}`} stroke={BODY} strokeWidth={30} /><path d={`M -88 88 L ${-88 + 176 * k} ${88 - 176 * k}`} stroke={color} strokeWidth={14} strokeLinecap="round" /></> : null;
};
const Missile: React.FC<{f: number; hot?: boolean; deg?: number}> = ({f, hot = true, deg = 38}) => (
  <g transform={`rotate(${deg})`}>
    {hot && <path d={`M -15 72 Q 0 ${112 + 16 * Math.sin(f * 1.7)} 15 72 Z`} fill={RED} />}
    <path d="M 0 -98 C 25 -68 27 -36 27 0 V 60 H -27 V 0 C -27 -36 -25 -68 0 -98 Z" {...L} />
    <path d="M -27 22 L -52 66 H -27 M 27 22 L 52 66 H 27" {...L} />
    <path d="M -25 -40 H 25" stroke={RED} strokeWidth={11} />
  </g>
);
const EyeShape: React.FC<{f: number; open?: boolean}> = ({f, open = true}) => open ? (
  <g><path d="M -94 0 Q 0 -92 94 0 Q 0 92 -94 0 Z" {...L} /><circle cx={10 * Math.sin(f * 0.12)} r={29} fill={RED} stroke={C.ivory} strokeWidth={8} /></g>
) : (
  <g fill="none" stroke={C.ivory} strokeWidth={11} strokeLinecap="round"><path d="M -92 -8 Q 0 74 92 -8" /><path d="M -58 26 L -76 54 M -20 42 L -26 74 M 20 42 L 26 74 M 58 26 L 76 54" /></g>
);
const rot = (deg: number, x = 0, y = 0) => `rotate(${deg} ${x} ${y})`;

const DRAW: Record<IconName, (f: number, t?: string) => React.ReactNode> = {
  missile: (f) => <g transform={`translate(${1.5 * Math.sin(f * 1.3)} ${-f * 0.35})`}><Missile f={f} /></g>,
  missileOff: (f) => <><Missile f={f} hot={f < 6} />{slash(f, C.gold)}</>,
  speech: (f) => (
    <g><path d="M -92 -70 H 92 V 46 H -14 L -52 88 V 46 H -92 Z" {...L} />
      {[-44, 0, 44].map((x, i) => <circle key={x} cx={x} cy={-12} r={11} fill={C.gold} opacity={f > 4 + i * 4 ? 1 : 0.15} />)}</g>
  ),
  ask: (f) => (
    <g transform={rot(3 * Math.sin(f * 0.18))}><path d="M -92 -84 H 92 V 46 H -14 L -52 90 V 46 H -92 Z" {...L} />
      <g transform="translate(0 -20) scale(-1 1)"><path d="M -25 -22 C -25 -54 27 -54 27 -20 C 27 4 0 2 0 26" fill="none" stroke={C.gold} strokeWidth={15} strokeLinecap="round" /><circle cy={48} r={9} fill={C.gold} /></g></g>
  ),
  calendar: (f, t = '26') => {
    const k = tw(f, [2, 9], [0, 1], easeOut);
    return (
      <g><rect x={-88} y={-74} width={176} height={162} rx={16} {...L} /><path d="M -88 -30 H 88" {...L} /><rect x={-84} y={-70} width={168} height={38} fill={RED} />
        <path d="M -46 -92 V -58 M 46 -92 V -58" {...L} />
        <text y={34} textAnchor="middle" dominantBaseline="central" fontFamily={FONT.arabic} fontWeight={700} fontSize={96} fill={C.ivory}>{t}</text>
        {k < 1 && <path d={`M -84 -26 H 84 V ${-26 + 108 * (1 - k)} L ${84 - 60 * k} ${-14 + 98 * (1 - k)} H -84 Z`} fill="#C9C2AE" />}</g>
    );
  },
  cap: () => (
    <g><path d="M -98 -26 C -92 -78 92 -78 98 -26 C 70 -4 -70 -4 -98 -26 Z" {...L} /><path d="M -66 -12 V 26 C -30 38 30 38 66 26 V -12" {...L} /><path d="M -68 28 C -46 72 46 72 68 28 C 30 42 -30 42 -68 28 Z" {...L} fill={C.ivory} />
      <path d="M 0 -52 l 7 15 16 2 -12 11 3 16 -14 -8 -14 8 3 -16 -12 -11 16 -2 Z" fill={C.gold} /></g>
  ),
  board: (f) => ( // a lieutenant colonel's shoulder board: two gaps, two stars
    <g transform={rot(-62)}><path d="M -44 -98 H 44 V 74 L 24 98 H -24 L -44 74 Z" {...L} /><path d="M -16 -92 V 92 M 16 -92 V 92" stroke={RED} strokeWidth={7} />
      {[-26, 26].map((x, i) => f > 3 + i * 5 ? <path key={x} transform={`translate(${x} -46) scale(1.15)`} d="M 0 -18 l 6 12 13 2 -10 9 2 13 -11 -6 -11 6 2 -13 -10 -9 13 -2 Z" fill={C.gold} /> : null)}<circle cy={62} r={8} fill={C.gold} /></g>
  ),
  handset: (f) => (
    <g><g transform={rot(-32 + 3 * Math.sin(f * 0.5))}><path d="M -92 6 C -92 -52 92 -52 92 6 V 34 H 44 V 8 C 30 -8 -30 -8 -44 8 V 34 H -92 Z" {...L} /></g>
      {[0, 1, 2].map((i) => <path key={i} d={`M ${30 + i * 22} ${52 + i * 4} A ${34 + i * 24} ${34 + i * 24} 0 0 0 ${62 + i * 14} ${10 - i * 12}`} fill="none" stroke={C.gold} strokeWidth={9} strokeLinecap="round" opacity={(f / 4) % 4 > i ? 1 : 0.12} />)}</g>
  ),
  radar: (f) => <g><path d="M -20 88 L 0 16 L 20 88 M -48 90 H 48" {...L} /><g transform={rot(-24 + 9 * Math.sin(f * 0.11))}><path d="M -80 -34 C -58 38 58 38 80 -34 Z" {...L} /><path d="M 0 12 V -62" {...L} /><circle cy={-70} r={10} fill={RED} /></g></g>,
  staff: () => <g><path d="M -92 88 V -8 H -46 V -46 H 46 V -8 H 92 V 88 Z" {...L} /><path d="M 0 -92 l 8 17 18 2 -13 13 3 18 -16 -9 -16 9 3 -18 -13 -13 18 -2 Z" fill={C.gold} />{[-68, -23, 23, 68].map((x) => <path key={x} d={`M ${x} 22 V 60`} stroke={C.ivory} strokeWidth={12} />)}</g>,
  chip: (f) => <g><path d={[-44, 0, 44].map((a) => `M ${a} -92 V 92 M -92 ${a} H 92`).join(' ')} {...L} /><rect x={-64} y={-64} width={128} height={128} rx={12} {...L} /><rect x={-26} y={-26} width={52} height={52} fill={C.gold} opacity={0.55 + 0.45 * Math.sin(f * 0.6)} /></g>,
  tape: (f) => <g><rect x={-94} y={-72} width={188} height={144} rx={16} {...L} />{[-44, 44].map((x) => <g key={x} transform={`translate(${x} -8) rotate(${f * 9})`}><circle r={34} {...L} />{[0, 120, 240].map((a) => <path key={a} transform={`rotate(${a})`} d="M 0 -12 V -26" stroke={C.gold} strokeWidth={9} />)}</g>)}<path d="M -60 50 H 60" stroke={C.ivory} strokeWidth={9} strokeLinecap="round" /></g>,
  gear: (f) => (
    <g><g transform={rot(tw(f, [0, 14], [-50, 0], easeOut))}>{Array.from({length: 8}).map((_, i) => <rect key={i} transform={`rotate(${i * 45})`} x={-17} y={-96} width={34} height={40} rx={6} {...L} />)}<circle r={66} {...L} /></g>
      {f > 8 && <path d="M -30 2 L -8 26 L 34 -24" fill="none" stroke={C.gold} strokeWidth={17} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - tw(f, [8, 14], [0, 1], easeOut)} />}</g>
  ),
  trefoil: (f) => <g><circle r={92} {...L} /><g transform={rot(f * 0.5)}>{[0, 120, 240].map((a) => <path key={a} transform={`rotate(${a})`} d="M -13 -23 L -36 -63 A 72 72 0 0 1 36 -63 L 13 -23 A 26 26 0 0 0 -13 -23 Z" fill={RED} />)}</g><circle r={14} fill={RED} /></g>,
  bellOff: (f) => <><g transform={rot(f < 5 ? 10 * Math.sin(f * 2.4) : 0, 0, -80)}><path d="M -64 48 C -44 20 -52 -14 -44 -36 C -34 -74 34 -74 44 -36 C 52 -14 44 20 64 48 Z" {...L} /><path d="M -80 50 H 80" {...L} /><path d="M -18 66 A 18 18 0 0 0 18 66" {...L} /><path d="M 0 -72 V -88" {...L} /></g>{slash(f, C.gold)}</>,
  scales: (f) => {
    const a = 13 * Math.sin(f * 0.17), y = (s: number) => s * 78 * Math.sin((a * Math.PI) / 180);
    return <g><path d="M 0 -78 V 86 M -46 88 H 46" {...L} /><path d={`M -78 ${-60 + y(-1)} L 78 ${-60 + y(1)}`} {...L} /><circle cy={-60} r={11} fill={C.gold} />
      {[-1, 1].map((s) => <g key={s} transform={`translate(${s * 78} ${-60 + y(s)})`}><path d="M 0 0 L -30 62 H 30 Z" {...L} fill="none" strokeWidth={6} /><path d="M -36 62 H 36 C 28 88 -28 88 -36 62 Z" {...L} fill={s < 0 ? RED : C.ivory} /></g>)}</g>;
  },
  sweep: (f) => <g><circle r={92} {...L} /><circle r={56} fill="none" stroke={C.ivory} strokeWidth={4} opacity={0.5} /><path d="M -92 0 H 92 M 0 -92 V 92" stroke={C.ivory} strokeWidth={4} opacity={0.35} />
    <g transform={rot(f * 9)}>{Array.from({length: 12}).map((_, i) => <path key={i} d="M 0 0 L 0 -86" transform={`rotate(${-i * 4})`} stroke={C.gold} strokeWidth={8} opacity={0.9 - i * 0.075} />)}</g><circle r={8} fill={C.ivory} /></g>,
  eye: (f) => <EyeShape f={f} />,
  eyeOff: (f) => <EyeShape f={f} open={f < 5} />,
  sunCloud: (f) => <g><g transform="translate(26 -26)"><g transform={rot(f * 0.8)}>{Array.from({length: 10}).map((_, i) => <path key={i} transform={`rotate(${i * 36})`} d="M 0 -56 V -76" stroke={C.gold} strokeWidth={10} strokeLinecap="round" />)}</g><circle r={42} fill={C.gold} /></g>
    <path transform={`translate(${-tw(f, [0, 20], [26, 0], easeOut)} 0)`} d="M -58 78 C -104 78 -104 22 -62 22 C -56 -18 6 -20 16 16 C 60 6 76 78 30 78 Z" {...L} /></g>,
  yes: (f) => <g><circle r={90} {...L} /><path d="M -40 2 L -10 34 L 44 -32" fill="none" stroke={C.gold} strokeWidth={18} strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - tw(f, [2, 8], [0, 1], easeOut)} /></g>,
  no: (f) => <g><circle r={90} {...L} /><path d="M -34 -34 L 34 34 M 34 -34 L -34 34" fill="none" stroke={RED} strokeWidth={18} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - tw(f, [2, 8], [0, 1], easeOut)} /></g>,
};
/** A missile flying along a path (deg: 0 = up). */
export const MissileHead: React.FC<{f: number; x: number; y: number; deg: number; s?: number}> = ({f, x, y, deg, s = 0.42}) => <g transform={`translate(${x} ${y}) scale(${s})`}><Missile f={f} deg={deg} /></g>;
/** For use inside another <svg>. */
export const IconG: React.FC<{name: IconName; f: number; on?: number; x: number; y: number; s?: number; t?: string}> = ({name, f, on = 0, x, y, s = 1, t}) => f < on ? null : (
  <g transform={`translate(${x} ${y}) scale(${s * (f - on < 4 ? tw(f, [on, on + 3], [0.6, 1.1], easeOut) : tw(f, [on + 3, on + 7], [1.1, 1], easeOut))})`}>{DRAW[name](f - on, t)}</g>
);
/** On its own layer, with a soft shadow so it reads over a picture. */
export const Icon: React.FC<React.ComponentProps<typeof IconG>> = (p) => p.f < (p.on ?? 0) ? null : (
  <Svg style={{filter: 'drop-shadow(0 8px 22px rgba(0,0,0,0.75))'}}><IconG {...p} /></Svg>
);
