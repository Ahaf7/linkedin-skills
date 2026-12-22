// EP.004 «ماذا لو توقّفت الأقمار الصناعية عن تحديد موقعك؟» (projects/gps), from the founder's brief (21 Dec 2026).
// One thread from the hook to the outro: the same phone (a frozen dot in the car, the clock widget at home), and one
// clock line that ties the bank, the towers and the grid. The only 3D shot is the satellite over the Earth (s02, Blender
// plate); everything else is 2D/2.5D in the hybrid style. The real 2016 event and the 2019 estimate never share a
// frame: a held silence and «سيناريو افتراضي» separate them (brief p.2). No loss counter, no blackout, no money falling.
// The last story scene hands NFQ's outro its ring: the clock widget's bezel becomes it (transition of this episode).
import React, {useMemo} from 'react';
import {AbsoluteFill, random, useCurrentFrame} from 'remotion';
import {BRAND} from '../brand';
import {BAND2, C, FONT, NUM2, SAFE, TITLE2} from '../theme';
import {easeIn, easeOut, fadeIn, fadeOut, keys, tw} from '../lib/anim';
import {Svg} from '../library/Stage';
import {RegionMap, useRegion} from '../library/Maps';
import {NamePlate} from '../library/NamePlate';
import {Plate} from './Plate3D';
import {RING} from '../library/ClosingSlogan';
import {at, endOf, SceneProps} from './types';

const B = BRAND.color;
const SIG = '#8FD0D8';       // signal light (cool, so the brand's gold stays for words and numbers)
const DOT = '#4FA3D9';       // the location dot
const NIGHT = '#0E1622';
const FREEZE = 48;           // s01: the frame where the dot freezes (nav_ping is cut at 1.6 s)

const reveal = (f: number, t0: number, dur = 16): React.CSSProperties => {
  const k = tw(f, [t0, t0 + dur], [0, 1], easeOut);
  return {opacity: k, translate: `0 ${(1 - k) * 20}px`, filter: k < 1 ? `blur(${(1 - k) * 5}px)` : undefined};
};

const Top: React.FC<{y: number; children: React.ReactNode; style?: React.CSSProperties}> = ({y, children, style}) => (
  <div style={{position: 'absolute', top: y, left: SAFE.left, right: SAFE.right - 80, textAlign: 'center', ...style}}>{children}</div>
);

const Chip: React.FC<{f: number; t: number; size?: number; color?: string; children: React.ReactNode}> = ({f, t, size = 30, color = C.silver, children}) => (
  <div style={{...BAND2, display: 'inline-block', fontSize: size, padding: `${size * 0.2}px ${size * 0.6}px`, color, ...reveal(f, t, 12)}}>{children}</div>
);

/** Source line, smaller than the subtitle, about 1 s after its line (type v2 rule). */
const Source: React.FC<{f: number; t: number; y?: number; children: React.ReactNode}> = ({f, t, y = 1150, children}) => (
  <div style={{position: 'absolute', top: y, left: 0, right: 0, textAlign: 'center', opacity: fadeIn(f, t, 10)}}>
    <span style={{...BAND2, display: 'inline-block', fontSize: 26, padding: '4px 16px', color: C.silverDim}}>{children}</span>
  </div>
);

const Stars: React.FC<{f: number; o?: number; seed?: string}> = ({f, o = 1, seed = 'st'}) => {
  const s = useMemo(() => Array.from({length: 90}, (_, i) => ({
    x: random(`${seed}x${i}`) * 1080, y: random(`${seed}y${i}`) * 1920, r: 0.8 + random(`${seed}r${i}`) * 2.2, p: random(`${seed}p${i}`) * 6,
  })), [seed]);
  return (
    <Svg>
      {s.map((d, i) => <circle key={i} cx={d.x} cy={d.y} r={d.r} fill="#EDE6D6" opacity={o * (0.35 + 0.35 * Math.sin(f / 14 + d.p))} />)}
    </Svg>
  );
};

// ------------------------------------------------------------------ the phone and its map
/** A navigation map, north-up, scrolling with `s` (pixels travelled); the dot stays near the screen's lower third. */
const NavMap: React.FC<{w: number; h: number; s: number; lost: number; f: number}> = ({w, h, s, lost, f}) => {
  const blocks = useMemo(() => Array.from({length: 40}, (_, i) => ({
    x: (i % 4) * 92 - 40 + random(`bx${i}`) * 16, y: Math.floor(i / 4) * 120 + random(`by${i}`) * 20,
    w: 60 + random(`bw${i}`) * 18, h: 80 + random(`bh${i}`) * 26,
  })), []);
  const y0 = h * 0.68, off = s % 1200;
  const halo = 26 + 120 * lost;
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} style={{position: 'absolute', inset: 0}}>
      <rect width={w} height={h} fill="#1B2634" />
      <g transform={`translate(0 ${off - 1200})`}>
        {[0, 1200].map((k) => (
          <g key={k} transform={`translate(0 ${k})`}>
            {blocks.map((b, i) => <rect key={i} x={b.x} y={b.y} width={b.w} height={b.h} rx={6} fill="#243245" />)}
            {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((r) => <line key={r} x1={0} x2={w} y1={r * 120 - 12} y2={r * 120 - 12} stroke="#33445A" strokeWidth={9} />)}
          </g>
        ))}
        <rect x={w / 2 - 14} y={-200} width={28} height={2800} fill="#3A4C63" />
      </g>
      {/* the route ahead */}
      <line x1={w / 2} y1={-10} x2={w / 2} y2={y0} stroke={DOT} strokeWidth={14} strokeLinecap="round" opacity={0.85 - 0.5 * lost} />
      {/* accuracy halo grows as the fix is lost */}
      <circle cx={w / 2} cy={y0} r={halo} fill={lost > 0 ? '#9AA7B5' : DOT} opacity={0.18 + 0.05 * Math.sin(f / 4) * lost} />
      <circle cx={w / 2} cy={y0} r={17} fill={lost > 0.5 ? '#8C96A2' : DOT} stroke="#F2EDE2" strokeWidth={5} />
      <path d={`M ${w / 2} ${y0 - 11} l 8 15 l -8 -4 l -8 4 z`} fill="#F2EDE2" opacity={1 - lost} />
    </svg>
  );
};

const Phone: React.FC<{x: number; y: number; w?: number; h?: number; glow?: number; children: React.ReactNode}> = ({x, y, w = 330, h = 640, glow = 1, children}) => (
  <div style={{position: 'absolute', left: x - w / 2, top: y - h / 2, width: w, height: h, borderRadius: 52, background: '#0A0C0E',
    border: '3px solid #2C3134', boxShadow: `0 0 ${70 * glow}px rgba(120,180,220,${0.28 * glow}), 0 30px 60px rgba(0,0,0,0.5)`}}>
    <div style={{position: 'absolute', inset: 12, borderRadius: 42, overflow: 'hidden'}}>{children}</div>
  </div>
);

// ------------------------------------------------------------------ s01 the hook: a frozen dot in a moving car
/** Night drive seen through the windscreen (2.5D): sky, a lit skyline, lamps and lane marks that never stop. */
const Drive: React.FC<{f: number}> = ({f}) => {
  const lamps = [0, 1, 2, 3, 4, 5];
  const town = useMemo(() => Array.from({length: 26}, (_, i) => ({x: i * 44 - 30, h: 60 + random(`th${i}`) * 170, w: 36 + random(`tw${i}`) * 22})), []);
  const HZ = 700; // horizon
  return (
    <Svg>
      <defs>
        <linearGradient id="nsky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" stopColor="#0B111B" /><stop offset="0.7" stopColor="#1A2A3A" /><stop offset="1" stopColor="#3A4A55" />
        </linearGradient>
      </defs>
      <rect width={1080} height={HZ} fill="url(#nsky)" />
      {town.map((t, i) => (
        <g key={i}>
          <rect x={t.x} y={HZ - t.h} width={t.w} height={t.h} fill="#141C26" />
          {Array.from({length: 6}).map((_, k) => random(`win${i}${k}`) > 0.55 &&
            <rect key={k} x={t.x + 6 + (k % 2) * 14} y={HZ - t.h + 12 + Math.floor(k / 2) * 22} width={7} height={9} fill="#D9B46A" opacity={0.75} />)}
        </g>
      ))}
      <path d={`M 0 ${HZ} L 1080 ${HZ} L 1080 1920 L 0 1920 Z`} fill="#161B21" />
      <path d={`M 500 ${HZ} L 580 ${HZ} L 1180 1920 L -100 1920 Z`} fill="#22282F" />
      {/* lane marks stream toward the viewer at a constant speed: the car never stops */}
      {Array.from({length: 7}).map((_, i) => {
        const z = (((i / 7 + f * 0.018) % 1) + 1) % 1;            // 0 at the horizon, 1 at the bonnet
        const p = z * z;
        const y = HZ + p * 1200, len = 6 + p * 160, wd = 3 + p * 22;
        return <rect key={i} x={540 - wd / 2} y={y} width={wd} height={len} fill="#D8CDB4" opacity={0.75} />;
      })}
      {lamps.map((i) => {
        const z = (((i / 6 + f * 0.012) % 1) + 1) % 1;
        const p = z * z;
        return [-1, 1].map((s) => {
          const x = 540 + s * (60 + p * 900), y = HZ - 10 - p * 520;
          return (
            <g key={`${i}${s}`} opacity={Math.min(1, z * 3)}>
              <line x1={x} y1={HZ + p * 400} x2={x} y2={y} stroke="#2B3138" strokeWidth={2 + p * 14} />
              <circle cx={x} cy={y} r={3 + p * 26} fill="#F0C77A" opacity={0.85} />
              <circle cx={x} cy={y} r={14 + p * 90} fill="#F0C77A" opacity={0.08} />
            </g>
          );
        });
      })}
      {/* the dashboard */}
      <path d="M -40 1760 Q 540 1660 1120 1760 L 1120 1960 L -40 1960 Z" fill="#0C0E11" />
    </Svg>
  );
};

export const GpsHook: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const lost = tw(f, [FREEZE, FREEZE + 30], [0, 1], easeOut);
  const s = Math.min(f, FREEZE) * 7;               // the map stops scrolling at the freeze; the road does not
  const tilt = keys(f, [[p.dur - 22, 0], [p.dur, 1]], easeIn); // camera tilts up into the night sky (to s02)
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <AbsoluteFill style={{translate: `0 ${tilt * 1100}px`}}>
        <Drive f={f} />
        <Phone x={540} y={930} w={310} h={600} glow={1 - 0.4 * lost}>
          <NavMap w={286} h={576} s={s} lost={lost} f={f} />
          {/* guidance banner: an arrow and a distance that stops counting down */}
          <div style={{position: 'absolute', top: 18, left: 14, right: 14, height: 76, borderRadius: 18, background: '#1F5E8C',
            opacity: 1 - 0.55 * lost, display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 20px', direction: 'rtl'}}>
            <svg width={46} height={46} viewBox="-23 -23 46 46"><path d="M 0 16 L 0 -4 L -10 -4 L 2 -18 L 14 -4 L 4 -4 L 4 16 Z" fill="#F2EDE2" transform="rotate(30)" /></svg>
            <div style={{...NUM2, fontSize: 40, textShadow: 'none', WebkitTextStroke: '0px', color: '#F2EDE2'}}>
              {Math.max(120, 300 - Math.round(Math.min(f, FREEZE) * 3.6))} م
            </div>
          </div>
        </Phone>
      </AbsoluteFill>
      <AbsoluteFill style={{opacity: tilt}}><Stars f={f} o={tilt} seed="s1" /></AbsoluteFill>
      <Top y={250} style={{opacity: 1 - tilt}}>
        <div style={{...TITLE2, fontSize: 88, whiteSpace: 'nowrap', ...reveal(f, 4, 12)}}>
          ضياعك <span style={{color: C.gold}}>أقلّ مشاكلك</span>
        </div>
      </Top>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s02 the 3D satellite (plate) + its clock
const SAT = {x: 540, y: 680};  // where the satellite's body sits on the plate (checked on the stills)

export const GpsSky: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const pulse = (t0: number) => {
    const k = tw(f, [t0, t0 + 26], [0, 1], easeOut);
    return k > 0 && k < 1 ? <circle cx={SAT.x} cy={SAT.y} r={40 + 300 * k} fill="none" stroke={B.lamp} strokeWidth={6 * (1 - k)} opacity={0.85 * (1 - k)} /> : null;
  };
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <AbsoluteFill style={{opacity: fadeIn(f, 0, 8)}}><Plate src={p.plate} /></AbsoluteFill>
      <Svg>
        {pulse(c1 + 18)}
        {pulse(c1 + 36)}
        {pulse(c1 + 54)}
      </Svg>
      <NamePlate ar="جي بي إس" en="GPS" role="النظام العالمي لتحديد المواقع" x={540} y={170} o={fadeIn(f, at(p, 1) - 4, 10) * fadeOut(f, p.dur, 10)} size={60} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s03 position from time: signals converge
const SATS = [{x: 170, y: 250}, {x: 420, y: 150}, {x: 700, y: 190}, {x: 930, y: 290}];

const SatIcon: React.FC<{x: number; y: number; o?: number; amber?: number}> = ({x, y, o = 1, amber = 0}) => (
  <g transform={`translate(${x} ${y})`} opacity={o}>
    <rect x={-30} y={-7} width={22} height={14} fill="#2E4A6E" stroke="#6C88A6" strokeWidth={1.5} />
    <rect x={8} y={-7} width={22} height={14} fill="#2E4A6E" stroke="#6C88A6" strokeWidth={1.5} />
    <rect x={-8} y={-10} width={16} height={20} rx={2} fill={amber > 0.5 ? B.bronzeLit : '#C9A15A'} />
    <circle r={20} fill="none" stroke={amber > 0.5 ? '#E0874A' : SIG} strokeWidth={2} opacity={0.4} />
  </g>
);

export const GpsFix: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1);
  const D = {x: 540, y: 1030}; // the dot, on the map at the foot of the frame
  const lock = tw(f, [c1 + 6, c1 + 18], [0, 1], easeOut);
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <Stars f={f} seed="s3" />
      <Svg>
        <defs>
          <linearGradient id="g3" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={NIGHT} stopOpacity={0} /><stop offset="1" stopColor="#1B2634" /></linearGradient>
        </defs>
        <rect y={700} width={1080} height={700} fill="url(#g3)" />
        {/* the map seen from above, under the four satellites */}
        <g opacity={fadeIn(f, 0, 10)}>
          {[0, 1, 2, 3, 4].map((r) => <line key={r} x1={0} x2={1080} y1={860 + r * 90} y2={860 + r * 90} stroke="#2B3A4D" strokeWidth={8} />)}
          {[0, 1, 2, 3, 4, 5].map((r) => <line key={r} x1={90 + r * 180} x2={90 + r * 180} y1={820} y2={1260} stroke="#2B3A4D" strokeWidth={8} />)}
        </g>
        {SATS.map((s, i) => {
          const t0 = c0 + 4 + i * 7;                     // each signal leaves, and arrives a little later than the last
          const k = tw(f, [t0, t0 + 22 + i * 4], [0, 1]);
          const x = s.x + (D.x - s.x) * k, y = s.y + (D.y - s.y) * k;
          const arrived = k >= 1;
          const range = Math.hypot(D.x - s.x, D.y - s.y);
          return (
            <g key={i}>
              <SatIcon x={s.x} y={s.y} o={fadeIn(f, i * 3, 8)} />
              <line x1={s.x} y1={s.y} x2={x} y2={y} stroke={SIG} strokeWidth={3} strokeDasharray="10 12" strokeDashoffset={-f * 3} opacity={0.75} />
              {!arrived && k > 0 && <circle cx={x} cy={y} r={9} fill={SIG} />}
              {/* the range circle: distance = travel time x the speed of light */}
              <circle cx={s.x} cy={s.y} r={range} fill="none" stroke={SIG} strokeWidth={2} opacity={0.32 * tw(f, [c1 - 6 + i * 3, c1 + 4 + i * 3], [0, 1]) * (1 - 0.6 * lock)} />
            </g>
          );
        })}
        <circle cx={D.x} cy={D.y} r={26 + 90 * (1 - lock)} fill={lock > 0.5 ? DOT : '#9AA7B5'} opacity={0.2} />
        <circle cx={D.x} cy={D.y} r={17} fill={lock > 0.5 ? DOT : '#8C96A2'} stroke="#F2EDE2" strokeWidth={5} />
        {lock > 0 && <circle cx={D.x} cy={D.y} r={17 + 60 * lock} fill="none" stroke={DOT} strokeWidth={4 * (1 - lock)} opacity={1 - lock} />}
      </Svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s04 three linked shots on one clock line
/** The founder's core diagram: two towers, each with a row of receive/send slots on one frequency, aligned. `shift` is
 * the second row's offset in slot widths (0: in step); the overlap is shaded. Illustrative, not a 2016 measurement. */
export const Slots: React.FC<{x: number; y: number; w: number; o: number; shift?: number; label?: boolean}> = ({x, y, w, o, shift = 0, label = true}) => {
  const n = 4, sw = w / n, h = 70;
  const row = (dy: number, dx: number, name: string) => (
    <g transform={`translate(0 ${dy})`}>
      <text x={x + w + 24} y={h / 2 + 12} fontFamily={FONT.messiri} fontWeight={600} fontSize={30} fill={C.silver} textAnchor="start">{name}</text>
      {Array.from({length: n}).map((_, i) => {
        const send = i % 2 === 1;
        return (
          <g key={i}>
            <rect x={x + i * sw + dx} y={0} width={sw - 6} height={h} rx={8} fill={send ? '#E3B868' : '#86C9C2'} opacity={0.92} />
            {label && <text x={x + i * sw + dx + sw / 2 - 3} y={h / 2 + 11} fontFamily={FONT.messiri} fontWeight={700} fontSize={28} fill={C.ink} textAnchor="middle">{send ? 'إرسال' : 'استقبال'}</text>}
          </g>
        );
      })}
    </g>
  );
  return (
    <g opacity={o} transform={`translate(0 ${y})`}>
      {row(0, 0, 'البرج الأول')}
      {row(h + 22, shift * sw, 'البرج الثاني')}
      {shift !== 0 && Array.from({length: n - 1}).map((_, i) => (
        <rect key={i} x={x + (i + 1) * sw - 6} y={-6} width={Math.abs(shift) * sw + 6} height={2 * h + 34} fill="#C0392B" opacity={0.28} />
      ))}
    </g>
  );
};

const Tower: React.FC<{x: number; y: number; s?: number; f: number}> = ({x, y, s = 1, f}) => (
  <g transform={`translate(${x} ${y}) scale(${s})`}>
    <path d="M -34 0 L -8 -300 L 8 -300 L 34 0 Z" fill="none" stroke="#9BA6AF" strokeWidth={5} />
    {[0.25, 0.5, 0.75].map((k) => <line key={k} x1={-34 + 26 * k} y1={-300 * k} x2={34 - 26 * k} y2={-300 * k} stroke="#9BA6AF" strokeWidth={4} />)}
    <rect x={-22} y={-330} width={14} height={46} fill="#C7CDD1" /><rect x={8} y={-330} width={14} height={46} fill="#C7CDD1" />
    {[1, 2].map((k) => {
      const t = ((f / 30 + k * 0.5) % 1);
      return <circle key={k} cy={-310} r={30 + 120 * t} fill="none" stroke={SIG} strokeWidth={3} opacity={0.6 * (1 - t)} />;
    })}
  </g>
);

const Pylon: React.FC<{x: number; y: number}> = ({x, y}) => (
  <g transform={`translate(${x} ${y})`} stroke="#9BA6AF" strokeWidth={4} fill="none">
    <path d="M -40 0 L -10 -260 L 10 -260 L 40 0" /><line x1={-70} y1={-210} x2={70} y2={-210} /><line x1={-55} y1={-160} x2={55} y2={-160} />
    <line x1={-28} y1={-80} x2={28} y2={-80} />
  </g>
);

const Wave: React.FC<{x: number; y: number; w: number; f: number; o: number}> = ({x, y, w, f, o}) => (
  <path d={Array.from({length: 61}).map((_, i) => `${i ? 'L' : 'M'} ${x + (w * i) / 60} ${y + 34 * Math.sin((i / 60) * 4 * Math.PI - f / 6)}`).join(' ')}
    fill="none" stroke={B.lamp} strokeWidth={4} opacity={o} />
);

export const GpsSync: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1), c2 = at(p, 2);
  // one camera slides along the clock line: bank -> towers -> grid
  const pan = keys(f, [[c1 - 10, 0], [c1 + 6, 1], [c2 - 10, 1], [c2 + 6, 2]], easeOut);
  const X = -pan * 1080;
  const stamp = tw(f, [c0 + 28, c0 + 34], [1.6, 1], easeOut);
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <Svg>
        {/* the clock line: one beat for all three worlds */}
        <line x1={0} x2={1080} y1={330} y2={330} stroke={B.bronzeLit} strokeWidth={3} opacity={0.7} />
        {Array.from({length: 28}).map((_, i) => {
          const x = ((i * 60 - pan * 360 - f * 2) % 1680 + 1680) % 1680 - 300;
          return <line key={i} x1={x} x2={x} y1={i % 5 ? 318 : 306} y2={342} stroke={B.bronzeLit} strokeWidth={i % 5 ? 2 : 4} opacity={0.7} />;
        })}
        <g transform={`translate(${X} 0)`}>
          {/* 1. the bank transfer, stamped to the microsecond */}
          <g opacity={fadeIn(f, 0, 8)}>
            <rect x={200} y={560} width={680} height={440} rx={34} fill="#EEE4CE" />
            <circle cx={790} cy={650} r={42} fill="#4F7E7C" />
            <path d="M 772 650 l 12 12 l 24 -26" stroke="#EEE4CE" strokeWidth={8} fill="none" strokeLinecap="round" />
            <rect x={270} y={760} width={400} height={18} rx={9} fill="#B9AE98" />
            <rect x={270} y={800} width={300} height={18} rx={9} fill="#CFC5B0" />
            <g transform={`translate(540 905) scale(${stamp})`} opacity={fadeIn(f, c0 + 28, 4)}>
              <rect x={-230} y={-50} width={460} height={96} rx={14} fill="none" stroke={B.bronze} strokeWidth={5} />
              <text x={0} y={18} fontFamily={FONT.messiri} fontWeight={700} fontSize={50} fill={B.bronze} textAnchor="middle" direction="ltr">21:52:07.000318</text>
            </g>
          </g>
          {/* 2. two towers in a 2.5D city, their send/receive slots in step */}
          <g transform="translate(1080 0)">
            {Array.from({length: 14}).map((_, i) => <rect key={i} x={i * 80 - 20} y={1240 - 120 - random(`c${i}`) * 260} width={70} height={400} fill="#17212D" />)}
            <rect y={1240} width={1080} height={700} fill="#10161E" />
            <Tower x={300} y={1240} f={f} /><Tower x={780} y={1240} s={0.9} f={f} />
            <Slots x={150} y={520} w={560} o={tw(f, [c1 + 4, c1 + 16], [0, 1])} />
          </g>
          {/* 3. the grid: two substations, two readings compared at the same instant */}
          <g transform="translate(2160 0)">
            <rect y={1240} width={1080} height={200} fill="#10161E" />
            <Pylon x={220} y={1240} /><Pylon x={540} y={1210} /><Pylon x={860} y={1240} />
            <path d="M 150 1030 Q 380 1080 470 1050 Q 640 1000 790 1030 Q 900 1060 930 1030" stroke="#6F7A84" strokeWidth={3} fill="none" />
            <text x={300} y={520} fontFamily={FONT.messiri} fontWeight={600} fontSize={32} fill={C.silver} textAnchor="middle">محطة أ</text>
            <text x={780} y={520} fontFamily={FONT.messiri} fontWeight={600} fontSize={32} fill={C.silver} textAnchor="middle">محطة ب</text>
            <Wave x={160} y={640} w={280} f={f} o={tw(f, [c2 + 4, c2 + 14], [0, 1])} />
            <Wave x={640} y={640} w={280} f={f} o={tw(f, [c2 + 10, c2 + 20], [0, 1])} />
            {/* the same instant on both */}
            <line x1={300} x2={300} y1={570} y2={720} stroke={C.ivory} strokeWidth={3} strokeDasharray="8 8" opacity={tw(f, [c2 + 22, c2 + 30], [0, 1])} />
            <line x1={780} x2={780} y1={570} y2={720} stroke={C.ivory} strokeWidth={3} strokeDasharray="8 8" opacity={tw(f, [c2 + 22, c2 + 30], [0, 1])} />
            <path d="M 300 330 L 300 570 M 780 330 L 780 570" stroke={B.bronzeLit} strokeWidth={2} opacity={0.6 * tw(f, [c2 + 22, c2 + 30], [0, 1])} />
          </g>
        </g>
      </Svg>
      <Top y={190}><div style={{opacity: fadeIn(f, c0 + 30, 8) * (1 - tw(f, [c1 - 10, c1], [0, 1]))}}><Chip f={f} t={c0 + 30} size={34}>تمّت الحوالة</Chip></div></Top>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s05 January 2016: a gap of about 13 µs
const DateCard: React.FC<{f: number; t: number; day: string; year: string; out?: number}> = ({f, t, day, year, out}) => (
  <div style={{position: 'absolute', top: 170, left: 0, right: 0, textAlign: 'center', opacity: fadeIn(f, t, 6) * (out ? fadeOut(f, out, 8) : 1),
    scale: String(tw(f, [t, t + 8], [1.15, 1]))}}>
    <span style={{...BAND2, display: 'inline-block', padding: '6px 28px', direction: 'rtl'}}>
      <span style={{...NUM2, fontSize: 72, color: C.glow, textShadow: 'none', WebkitTextStroke: '0px'}}>{day}</span>
      <span style={{...NUM2, fontSize: 72, marginRight: 18, textShadow: 'none', WebkitTextStroke: '0px'}}>{year}</span>
    </span>
  </div>
);

/** A graduated time scale zooming from seconds to microseconds: true time (ivory) and a GPS-driven clock (gold) that
 * reads ~13 µs behind. `z` 0..1 is the zoom (10^0 to 10^6 px per unit of the coarsest scale). */
const Graduation: React.FC<{f: number; z: number; o: number}> = ({f, z, o}) => {
  const ppS = 300 * Math.pow(10, 6 * z) / 1e6;          // pixels per microsecond
  const gap = 13 * ppS;                                  // the clocks' difference on screen
  const unit = z < 0.34 ? 'ثانية' : z < 0.67 ? 'جزء من ألف من الثانية' : 'جزء من مليون من الثانية';
  const step = z < 0.34 ? 1e6 : z < 0.67 ? 1e3 : 1;       // µs per major tick at this zoom
  const px = step * ppS;
  const ticks = px > 8 ? Array.from({length: 40}, (_, i) => i - 20) : [];
  const X0 = 700;                                        // true time sits here
  return (
    <g opacity={o}>
      <rect x={60} y={760} width={960} height={240} rx={24} fill="#141E2A" stroke="#2A3A4C" strokeWidth={3} />
      {ticks.map((i) => {
        const x = X0 + i * px;
        if (x < 70 || x > 1010) return null;
        return <line key={i} x1={x} x2={x} y1={800} y2={i % 5 ? 850 : 880} stroke={C.silver} strokeWidth={i % 5 ? 2 : 4} opacity={0.75} />;
      })}
      <text x={540} y={980} fontFamily={FONT.messiri} fontWeight={600} fontSize={30} fill={C.silverDim} textAnchor="middle">كل تدريجة: {unit}</text>
      {/* true time */}
      <line x1={X0} x2={X0} y1={790} y2={940} stroke={C.ivory} strokeWidth={6} />
      {/* the GPS-driven clock, behind */}
      <line x1={X0 - gap} x2={X0 - gap} y1={790} y2={940} stroke={B.lamp} strokeWidth={6} opacity={0.95} />
      {gap > 30 && <path d={`M ${X0 - gap} 925 L ${X0} 925`} stroke={B.lamp} strokeWidth={3} markerEnd="" opacity={0.8} />}
    </g>
  );
};

export const Gps2016: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3);
  const bad = tw(f, [c1 + 6, c1 + 12], [0, 1]) * (1 - tw(f, [endOf(p, 1) + 4, endOf(p, 1) + 14], [0, 1]));
  const z = keys(f, [[c2 - 4, 0], [c3 + 6, 1]], (t) => t * t * (3 - 2 * t));
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <Stars f={f} seed="s5" o={0.6} />
      <DateCard f={f} t={c0} day="يناير" year="2016" out={c2 + 6} />
      <Svg>
        {SATS.map((s, i) => (
          <g key={i}>
            <SatIcon x={s.x} y={s.y + 160} amber={i % 2 === 0 ? bad : 0} o={fadeIn(f, c0 + 6 + i * 2, 8)} />
            {/* the signal keeps arriving: positions were fine */}
            <line x1={s.x} y1={s.y + 180} x2={540} y2={1240} stroke={i % 2 === 0 && bad > 0.5 ? '#E0874A' : SIG} strokeWidth={2.5}
              strokeDasharray="10 12" strokeDashoffset={-f * 3} opacity={0.55 * fadeIn(f, c0 + 10, 10) * (1 - 0.5 * tw(f, [c2, c2 + 10], [0, 1]))} />
          </g>
        ))}
        <Graduation f={f} z={z} o={tw(f, [c2 - 6, c2 + 6], [0, 1])} />
      </Svg>
      <Top y={1040}>
        <div style={{...NUM2, fontSize: 76, color: C.glow, ...reveal(f, c3 + 8, 14)}}>نحو 13 ميكروثانية</div>
      </Top>
      <Source f={f} t={c3 + 38} y={1170}>حسب المعهد الأمريكي للمعايير والتقنية والموقع الرسمي لجي بي إس</Source>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s06 the signal still arrives... and if it didn't?
export const GpsCut: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const q = p.cues.length - 1;                     // «فماذا لو انقطعت؟»
  const c1 = at(p, q), e1 = endOf(p, q);
  const cut = tw(f, [c1 + 4, e1], [0, 1]);
  const sec = Math.floor(f / 30);
  const hand = (sec + tw(f % 30, [0, 6], [0, 1], easeOut)) * 6; // a ticking second hand that keeps going alone
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <Stars f={f} seed="s6" o={0.5} />
      <Svg>
        <SatIcon x={540} y={260} o={1 - 0.6 * cut} />
        {/* the signal: steady, then it dims and breaks */}
        {Array.from({length: 10}).map((_, i) => {
          const y0 = 300 + i * 52;
          const drop = cut * (30 + random(`d${i}`) * 260) * (random(`e${i}`) > 0.3 ? 1 : 0);
          return <line key={i} x1={540} x2={540} y1={y0 + drop} y2={y0 + 30 + drop} stroke={SIG} strokeWidth={5} opacity={(1 - cut) * 0.9 + cut * 0.15} />;
        })}
        {/* the local clock keeps time on its own, for a while */}
        <g transform="translate(540 1000)">
          <circle r={190} fill="#141E2A" stroke={B.bronzeLit} strokeWidth={6} />
          {Array.from({length: 60}).map((_, i) => (
            <line key={i} x1={0} x2={0} y1={-175} y2={i % 5 ? -162 : -148} stroke={C.silver} strokeWidth={i % 5 ? 2 : 5}
              transform={`rotate(${i * 6})`} opacity={0.8} />
          ))}
          <line x1={0} y1={0} x2={0} y2={-150} stroke={B.lamp} strokeWidth={5} transform={`rotate(${hand})`} strokeLinecap="round" />
          <circle r={10} fill={B.lamp} />
        </g>
      </Svg>
      <div style={{position: 'absolute', top: 1260, left: 0, right: 0, textAlign: 'center'}}>
        <Chip f={f} t={e1 + 6} size={40} color={C.glow}>سيناريو افتراضي</Chip>
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s07 the 2019 estimate: map + 30-day calendar
export const GpsCost: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c5 = at(p, Math.min(5, p.cues.length - 1));
  const proj = useRegion([[-125, 49.5], [-66, 24]], [[60, 420], [1020, 900]]);
  const names = ['جي بي إس', 'غاليليو', 'غلوناس', 'بايدو'];
  return (
    <AbsoluteFill style={{background: NIGHT}}>
      <Svg>
        <g opacity={fadeIn(f, 0, 10)}>
          <clipPath id="usclip"><rect x={40} y={400} width={1000} height={520} rx={24} /></clipPath>
          <g clipPath="url(#usclip)"><RegionMap proj={proj} land="#4A5A55" water="#14202C" /></g>
          <text x={560} y={690} fontFamily={FONT.kufi} fontWeight={700} fontSize={48} fill={C.ivory} textAnchor="middle" opacity={0.9}>الولايات المتحدة</text>
        </g>
        {/* the four constellations go dark, one by one */}
        {names.map((n, i) => {
          const off = tw(f, [c1 + 4 + i * 8, c1 + 12 + i * 8], [0, 1]);
          const x = 900 - i * 240;
          return (
            <g key={n} opacity={fadeIn(f, c1 - 6, 8)}>
              <SatIcon x={x - 30} y={230} o={1 - 0.75 * off} />
              <text x={x - 30} y={310} fontFamily={FONT.messiri} fontWeight={600} fontSize={30} fill={C.silver} textAnchor="middle" opacity={1 - 0.5 * off}>{n}</text>
              <line x1={x - 70} x2={x + 10} y1={210} y2={250} stroke="#C0392B" strokeWidth={5} opacity={off * 0.8} />
            </g>
          );
        })}
        {/* thirty days, filled once: a duration, not a running loss counter */}
        <g transform="translate(250 915)" opacity={fadeIn(f, c2 - 4, 8)}>
          {Array.from({length: 30}).map((_, i) => {
            const on = tw(f, [c2 + i * 1.2, c2 + 4 + i * 1.2], [0, 1]);
            return <rect key={i} x={(i % 10) * 60} y={Math.floor(i / 10) * 52} width={50} height={42} rx={6}
              fill={on > 0.5 ? '#8C6A3E' : '#1E2B38'} stroke="#3A4B5E" strokeWidth={2} />;
          })}
        </g>
      </Svg>
      <Top y={1085}>
        <div style={{...NUM2, fontSize: 80, color: C.glow, ...reveal(f, c5 + 6, 14)}}>نحو مليار دولار يوميًا</div>
        <div style={{marginTop: 10, opacity: fadeIn(f, c5 + 36, 10)}}>
          <span style={{...BAND2, display: 'inline-block', fontSize: 30, padding: '4px 18px', color: C.silver}}>متوسط تقديري • دراسة 2019</span>
        </div>
      </Top>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s08 back home: the same phone
const ClockFace: React.FC<{x: number; y: number; r: number; f: number; stop?: number; face?: number; ringO?: number}> = ({x, y, r, f, stop = 0, face = 1, ringO = 1}) => {
  const run = f * (1 - stop);                     // the hands slow, then stand still
  return (
    <g transform={`translate(${x} ${y})`}>
      <circle r={r} fill="#16130F" opacity={face} />
      {Array.from({length: 12}).map((_, i) => <line key={i} x1={0} x2={0} y1={-r * 0.9} y2={-r * 0.78} stroke={C.silver} strokeWidth={r * 0.03}
        transform={`rotate(${i * 30})`} opacity={0.85 * face} />)}
      <line x1={0} y1={0} x2={0} y2={-r * 0.5} stroke={C.ivory} strokeWidth={r * 0.05} strokeLinecap="round" transform={`rotate(${(21.8 / 12) * 360 + run * 0.02})`} opacity={face} />
      <line x1={0} y1={0} x2={0} y2={-r * 0.72} stroke={C.ivory} strokeWidth={r * 0.035} strokeLinecap="round" transform={`rotate(${52 * 6 + run * 0.25})`} opacity={face} />
      <line x1={0} y1={r * 0.12} x2={0} y2={-r * 0.8} stroke={B.lamp} strokeWidth={r * 0.02} strokeLinecap="round" transform={`rotate(${run * 6 / 1})`} opacity={face} />
      <circle r={r * 0.05} fill={B.lamp} opacity={face} />
      {/* the bezel: the same two rings as NFQ's outro badge (OutroBadge), so it can become them */}
      <circle r={r} fill="none" stroke={B.bronzeLit} strokeWidth={4} opacity={0.9 * ringO} />
      <circle r={r * (193 / 181)} fill="none" stroke={B.bronze} strokeWidth={1.5} opacity={0.45 * ringO} />
    </g>
  );
};

const HOME_CLOCK = {y: 692, r: 110};

export const GpsHome: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const row = (t: number) => tw(f, [t, t + 10], [0, 1], easeOut);
  return (
    <AbsoluteFill style={{background: '#14110E'}}>
      {/* a table at home under a warm lamp */}
      <AbsoluteFill style={{background: 'radial-gradient(60% 40% at 50% 45%, rgba(214,160,90,0.28) 0%, rgba(20,17,14,0) 70%)'}} />
      <AbsoluteFill style={{opacity: 1 - tw(f, [p.dur - 12, p.dur], [0, 1])}}>
      <Phone x={540} y={900} w={400} h={780} glow={0.6}>
        <div style={{position: 'absolute', inset: 0, background: '#1A1D21'}} />
        <div style={{position: 'absolute', top: 330, left: 18, right: 18, direction: 'rtl', display: 'flex', flexDirection: 'column', gap: 18}}>
          {[{t: 'آخر مكالمة', v: '21:47', at: c1 + 2}, {t: 'حوالة', v: '21:52', at: c1 + 24}].map((r) => (
            <div key={r.t} style={{borderRadius: 18, padding: '16px 18px', display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              background: `rgba(234,186,104,${0.08 + 0.22 * row(r.at)})`, border: `2px solid rgba(234,186,104,${0.15 + 0.6 * row(r.at)})`}}>
              <span style={{fontFamily: FONT.messiri, fontWeight: 600, fontSize: 30, color: C.ivory}}>{r.t}</span>
              <span style={{...NUM2, fontSize: 38, textShadow: 'none', WebkitTextStroke: '0px', color: row(r.at) > 0.5 ? C.glow : C.silverDim}}>{r.v}</span>
            </div>
          ))}
        </div>
      </Phone>
      </AbsoluteFill>
      {/* the phone's clock widget (it stays when the phone goes: the next scene lifts it) */}
      <Svg><ClockFace x={540} y={HOME_CLOCK.y} r={HOME_CLOCK.r} f={f} /></Svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s09 the question; the clock becomes NFQ's ring
export const GpsQuestion: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const qEnd = endOf(p, p.cues.length - 1);
  // the clock widget rises from the phone's place to the outro ring's place and size (RING), then stops
  const k = tw(f, [0, 26], [0, 1], easeOut);
  const x = 540, y = HOME_CLOCK.y + (RING.y - HOME_CLOCK.y) * k, r = HOME_CLOCK.r + (RING.d / 2 + 16 - HOME_CLOCK.r) * k;
  const stop = tw(f, [qEnd - 30, qEnd], [0, 1], easeOut);
  const face = 1 - tw(f, [qEnd - 2, p.dur - 4], [0, 1], easeIn); // the face goes, the empty ring waits
  const lines = (p.onscreen?.[0]?.text ?? '').split('\n');
  const qO = 1 - tw(f, [qEnd + 2, p.dur], [0, 1]);
  return (
    <AbsoluteFill style={{background: B.void}}>
      <AbsoluteFill style={{background: 'radial-gradient(60% 38% at 50% 33%, rgba(120,81,49,0.22) 0%, rgba(18,16,14,0) 70%)', opacity: 1 - 0.5 * stop}} />
      <Svg><ClockFace x={x} y={y} r={r} f={f} stop={stop} face={face} /></Svg>
      <div style={{position: 'absolute', top: 920, left: 70, right: 70, textAlign: 'center', opacity: qO}}>
        {lines.map((l, i) => (
          <div key={i} style={{...TITLE2, fontSize: 66, color: i === lines.length - 1 ? C.gold : C.ivory, ...reveal(f, 4 + i * 16, 16)}}>{l}</div>
        ))}
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ cover: the hook's frozen dot, one focal point
export const GpsCoverArt: React.FC = () => (
  <AbsoluteFill style={{background: NIGHT}}>
    <Drive f={60} />
    <Phone x={540} y={1080} w={380} h={720} glow={0.7}>
      <NavMap w={356} h={696} s={FREEZE * 7} lost={1} f={0} />
    </Phone>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(8,12,18,0.75) 0%, rgba(8,12,18,0.35) 30%, rgba(8,12,18,0) 45%)'}} />
    <div style={{position: 'absolute', top: 270, left: 70, right: 150, textAlign: 'center', direction: 'rtl'}}>
      <div style={{...TITLE2, fontSize: 124, lineHeight: 1.2, whiteSpace: 'nowrap'}}>ضياعك</div>
      <div style={{...TITLE2, fontSize: 124, lineHeight: 1.2, color: C.gold, whiteSpace: 'nowrap'}}>أقلّ مشاكلك</div>
    </div>
  </AbsoluteFill>
);
