// EP.005 Petrov, «الرجل الذي لم يصدّق الشاشة». One governing picture: a screen (phone -> red launch screen -> phone again).
// Cold dark world, alarm red the only accent, gold for key words. Hard cuts only; a new picture about every two seconds.
// One icon per spoken idea (StoryIcons), each with its own sound; the alarm is a short buzzer, heard once.
// The room is an illustration (Blender light, BakedRoom); no face, no re-enactment, no original screen is claimed.
import React, {useMemo} from 'react';
import {AbsoluteFill, Img, random, staticFile, useCurrentFrame} from 'remotion';
import {geoAzimuthalEqualArea, geoGraticule10, geoInterpolate, geoPath} from 'd3-geo';
import {feature, merge} from 'topojson-client';
import world50 from 'world-atlas/countries-50m.json';
import {BRAND} from '../brand';
import {C, FONT, NUM2, TITLE2} from '../theme';
import {easeIn, easeOut, fadeIn, keys, tw} from '../lib/anim';
import {Svg} from '../library/Stage';
import {Icon, IconG, MissileHead} from '../library/StoryIcons';
import {BakedRoom, Move} from '../library/BakedRoom';
import {RING} from '../library/ClosingSlogan';
import {at, endOf, SceneProps} from './types';

const K = {deep: '#05080C', field: '#0B1219', line: '#33444F', steel: '#7F95A1', pale: '#B9C6CC', red: '#D22A1E', redDeep: '#5E120D'};
const B = BRAND.color;
/** Frame inside phrase i at share k of its length (cuts that land on a word). */
const inside = (p: SceneProps, i: number, k: number) => Math.round(at(p, i) + (endOf(p, i) - at(p, i)) * k);

/** Hard cuts: the last shot whose start has passed is the only one mounted. Each shot gets its own local frame and length. */
const Cuts: React.FC<{dur: number; shots: [number, (f: number, n: number) => React.ReactNode][]}> = ({dur, shots}) => {
  const f = useCurrentFrame();
  let i = 0;
  while (i + 1 < shots.length && f >= shots[i + 1][0]) i++;
  const end = i + 1 < shots.length ? shots[i + 1][0] : dur;
  return <AbsoluteFill key={i}>{shots[i][1](f - shots[i][0], end - shots[i][0])}</AbsoluteFill>;
};

const Field: React.FC<{glow?: string; y?: number; children?: React.ReactNode}> = ({glow = 'rgba(70,98,114,0.30)', y = 42, children}) => (
  <AbsoluteFill style={{background: K.deep}}>
    <AbsoluteFill style={{background: `radial-gradient(75% 48% at 50% ${y}%, ${glow} 0%, rgba(5,8,12,0) 100%)`}} />
    {children}
  </AbsoluteFill>
);

/** One or two key words: they land in three frames, no float. */
const Key: React.FC<{f: number; on?: number; y: number; size?: number; color?: string; num?: boolean; x?: number; children: React.ReactNode}> = ({
  f, on = 0, y, size = 150, color = C.ivory, num, x = 500, children,
}) => f < on ? null : (
  <div style={{...(num ? NUM2 : TITLE2), position: 'absolute', left: x, top: y, translate: '-50% -50%', fontSize: size, color, whiteSpace: 'nowrap',
    textAlign: 'center', scale: String(tw(f, [on, on + 4], [1.16, 1], easeOut) + (f - on) * 0.0004)}}>{children}</div>
);

/** A living camera hand for the room pictures: slow push, never still. */
const push = (f: number, n: number, a = 1.03, b = 1.09, x = 0, y = 0, par = 0.5): Move => {
  const k = f / Math.max(1, n);
  return {zoom: a + (b - a) * k, x: x * (k - 0.5) * 2, y: y * (k - 0.5) * 2, par};
};
/** The red breathes slowly (2.3 s), it never strobes. */
const beat = (f: number) => 0.80 + 0.20 * Math.sin((f / 30) * ((2 * Math.PI) / 2.3));

const Low: React.FC<{o?: number}> = ({o = 0.84}) => <AbsoluteFill style={{background: `linear-gradient(180deg, rgba(5,8,12,0) 46%, rgba(5,8,12,${o}) 66%)`}} />;

// ------------------------------------------------------------------ the phone (first and last picture)
const ALERT = {x: 540, y: 640, r: 74};
const AlertMark: React.FC<{x: number; y: number; r: number; color?: string; mark?: number; fill?: number}> = ({x, y, r, color = K.red, mark = 1, fill = 1}) => (
  <g>
    <circle cx={x} cy={y} r={r} fill={color} opacity={fill} />
    <circle cx={x} cy={y} r={r} fill="none" stroke={color} strokeWidth={Math.max(5, r * 0.06)} />
    <g opacity={mark} fill={C.ivory}>
      <rect x={x - r * 0.085} y={y - r * 0.52} width={r * 0.17} height={r * 0.62} rx={r * 0.08} />
      <circle cx={x} cy={y + r * 0.36} r={r * 0.11} />
    </g>
  </g>
);
const Handset: React.FC<{f: number; shake?: number; card: number; title: string; ink?: number; dim?: number; children?: React.ReactNode}> = ({f, shake = 0, card, title, ink = 1, dim = 0, children}) => {
  const sx = shake * 7 * Math.sin(f * 2.9), sr = shake * 0.5 * Math.sin(f * 3.4 + 1);
  return (
    <AbsoluteFill style={{translate: `${sx}px 0`, rotate: `${sr}deg`}}>
      <div style={{position: 'absolute', left: 200, top: 300, width: 680, height: 1370, borderRadius: 104, background: '#07090B', border: '4px solid #2B353C',
        boxShadow: `0 0 130px rgba(150,190,210,${0.20 * (1 - dim)}), 0 50px 90px rgba(0,0,0,0.6)`}}>
        <div style={{position: 'absolute', inset: 18, borderRadius: 88, overflow: 'hidden', background: 'linear-gradient(170deg, #22323D 0%, #0F1920 52%, #0A1016 100%)'}}>
          <div style={{position: 'absolute', inset: 0, background: 'radial-gradient(70% 40% at 30% 78%, rgba(94,122,136,0.35), rgba(0,0,0,0))'}} />
          <div style={{position: 'absolute', top: 26, left: '50%', width: 170, height: 40, marginLeft: -85, borderRadius: 22, background: '#05070A'}} />
          <div style={{position: 'absolute', inset: 0, background: '#04070A', opacity: dim}} />
        </div>
      </div>
      <div style={{position: 'absolute', left: 246, top: 520, width: 588, height: 360, borderRadius: 46, background: 'rgba(226,232,232,0.10)',
        border: '2px solid rgba(226,232,232,0.16)', opacity: card * (1 - dim), translate: `0 ${(1 - card) * -90}px`}} />
      <div style={{opacity: card * (1 - dim), translate: `0 ${(1 - card) * -90}px`}}>
        <div style={{...TITLE2, position: 'absolute', left: 246, width: 588, top: 742, textAlign: 'center', fontSize: 74, WebkitTextStroke: '0px', opacity: ink}}>{title}</div>
      </div>
      <Svg style={{opacity: card, translate: `0 ${(1 - card) * -90}px`}}>{children ?? <AlertMark {...ALERT} />}</Svg>
    </AbsoluteFill>
  );
};

export const PtHook: React.FC<SceneProps> = (p) => {
  const cut = inside(p, 0, 0.47), no = inside(p, 1, 0.60); // «هجومٌ…» / «لا»
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => {
        const buzz = (f < 11 ? 1 : 0) + (f >= 15 && f < 26 ? 1 : 0);
        return <Field><AbsoluteFill style={{scale: String(1.20 + 0.14 * (f / n)), transformOrigin: '540px 560px'}}><Handset f={f} shake={buzz} card={tw(f, [0, 5], [0.55, 1], easeOut)} title="تنبيه" /></AbsoluteFill><Key f={f} on={0} x={540} y={1130} size={104} color={C.gold}>اليوم</Key></Field>;
      }],
      [cut, (f, n) => <AbsoluteFill><BakedRoom shot="wide" mode="3d" cold={0.7} alarm={1.0 * beat(f + 12)} wordOn={0.95} move={{zoom: tw(f, [0, n], [1.0, 2.1], (t) => t), y: 0.05}} /><Low /><Icon name="missile" f={f} on={4} x={500} y={1330} s={1.7} /></AbsoluteFill>],
      [at(p, 1) - 3, (f, n) => <AbsoluteFill><BakedRoom shot="low" cold={0.75} alarm={0.62 * beat(f)} word="" move={push(f, n, 1.03, 1.08, 0.012)} /><Low /><Icon name="speech" f={f} on={3} x={500} y={1330} s={1.6} /></AbsoluteFill>],
      [no - 2, (f) => (
        <AbsoluteFill>
          <BakedRoom shot="low" cold={0.5} alarm={0.16} word="" move={{zoom: 1.14 + f * 0.0007, par: 0.5}} />
          <Key f={f} y={700} size={500} num>لا</Key>
          <Icon name="missileOff" f={f} on={3} x={500} y={1280} s={1.7} />
        </AbsoluteFill>
      )],
    ]} />
  );
};

// ------------------------------------------------------------------ the map over the pole
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const topo = world50 as any;
const SOVIET = ['643', '804', '112', '398', '860', '795', '417', '762', '268', '051', '031', '498', '440', '428', '233'];
const FIELDS: [number, number][] = [[-111, 47.5], [-101.3, 48.2], [-104.8, 41.2], [-93.5, 38.7], [-103, 44.1]];
const TARGETS: [number, number][] = [[37.6, 55.7], [49, 57], [60.5, 56.8], [44, 49], [73, 55]];
const PolarMap: React.FC<{f: number; soviet?: number; us?: number; arcs?: number[]; back?: number; zoom?: number; labels?: number; fy?: number}> = ({
  f, soviet = 0, us = 0, arcs = [], back = 0, zoom = 1, labels = 1, fy = 900}) => {
  const m = useMemo(() => {
    const proj = geoAzimuthalEqualArea().rotate([30, -74, 84]).scale(760).translate([540, 870]).clipAngle(78);
    const path = geoPath(proj), g = topo.objects.countries.geometries;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const pick = (ids: string[]) => path(merge(topo, g.filter((x: any) => ids.includes(String(x.id)))) as any) ?? '';
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return {proj, land: path(feature(topo, topo.objects.countries) as any) ?? '', grid: path(geoGraticule10() as any) ?? '', su: pick(SOVIET), us: pick(['840'])};
  }, []);
  const lines = useMemo(() => FIELDS.map((a, i) => {
    const it = geoInterpolate(a, TARGETS[i]);
    return Array.from({length: 61}, (_, k) => m.proj(it(k / 60)) as [number, number]);
  }), [m]);
  const lab = (x: number, y: number, t: string, o: number) => (
    <text x={x} y={y} textAnchor="middle" direction="rtl" fontFamily={FONT.arabic} fontWeight={700} fontSize={50} fill={C.ivory} opacity={o}
      stroke="rgba(5,8,12,0.75)" strokeWidth={9} paintOrder="stroke">{t}</text>
  );
  return (
    <Field y={48}>
      <Svg>
        <g transform={`translate(540 ${fy}) scale(${zoom}) translate(-540 ${-fy})`}>
          <path d={m.grid} fill="none" stroke="rgba(127,149,161,0.13)" strokeWidth={2} />
          <path d={m.land} fill="#16212A" stroke="#2C3B45" strokeWidth={1.6} />
          <path d={m.us} fill="#33454F" opacity={us} />
          <path d={m.su} fill="#3B4D57" stroke={K.pale} strokeWidth={2.6} opacity={soviet} />
          {labels > 0 && lab(610, 1480, 'الولايات المتحدة', us * labels)}
          {labels > 0 && lab(400, 440, 'الاتحاد السوفيتي', soviet * labels)}
          {arcs.map((k, i) => {
            if (k <= 0) return null;
            const pts = lines[i], a = Math.floor(back * 60), b = Math.max(a, Math.round(k * 60));
            if (b <= a) return null;
            const head = pts[b];
            return (
              <g key={i}>
                <path d={'M' + pts.slice(a, b + 1).map((q) => q.join(' ')).join('L')} fill="none" stroke={K.red} strokeWidth={7} strokeLinecap="round" opacity={0.92} />
                {back < 1 && <MissileHead f={f + i * 3} x={head[0]} y={head[1]} deg={(Math.atan2(head[0] - pts[Math.max(0, b - 3)][0], pts[Math.max(0, b - 3)][1] - head[1]) * 180) / Math.PI} />}
                <circle cx={pts[0][0]} cy={pts[0][1]} r={9} fill={K.red} opacity={back > 0 ? 0 : 1} />
              </g>
            );
          })}
        </g>
      </Svg>
    </Field>
  );
};

/** The early-warning satellite over the Earth's edge, looking along it. */
const Watcher: React.FC<{f: number; n: number}> = ({f, n}) => (
  <Field y={70} glow="rgba(84,116,134,0.35)">
    <Svg>
      {Array.from({length: 70}).map((_, i) => <circle key={i} cx={random(`sx${i}`) * 1080} cy={random(`sy${i}`) * 1250} r={0.8 + random(`sr${i}`) * 1.8} fill={K.pale} opacity={0.5} />)}
      <defs>
        <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor={K.pale} stopOpacity="0.34" /><stop offset="1" stopColor={K.pale} stopOpacity="0" /></linearGradient>
      </defs>
      <circle cx={540} cy={2920 - f * 0.6} r={1560} fill="#0C151C" stroke="#5F7A88" strokeWidth={7} />
      <circle cx={540} cy={2920 - f * 0.6} r={1590} fill="none" stroke="rgba(120,160,180,0.16)" strokeWidth={46} />
      <g transform={`translate(${470 + f * 0.9} ${640 - f * 0.4}) rotate(${-14 + (f / n) * 5}) scale(${1.28 + f * 0.002})`}>
        <path d="M -20 86 L -300 1000 L 250 1000 L 20 86 Z" fill="url(#beam)" />
        <g fill="#24343E" stroke="#8DA2AD" strokeWidth={5} strokeLinejoin="round">
          <rect x={-268} y={-34} width={190} height={68} /><rect x={78} y={-34} width={190} height={68} />
          <path d="M -78 0 H -46 M 46 0 H 78" />
          <rect x={-46} y={-78} width={92} height={128} rx={10} fill="#31434D" />
          <path d="M -34 50 L -24 92 H 24 L 34 50 Z" fill="#16222A" />
        </g>
        <g stroke="#8DA2AD" strokeWidth={3} opacity={0.6}>{[-220, -173, -126, 126, 173, 220].map((x) => <path key={x} d={`M ${x} -34 V 34`} />)}</g>
        <circle cx={0} cy={-100} r={6} fill={K.red} opacity={f % 24 < 12 ? 1 : 0.2} />
      </g>
    </Svg>
  </Field>
);

export const PtAlarm: React.FC<SceneProps> = (p) => {
  const c1 = at(p, 1), one = inside(p, 1, 0.42), five = at(p, 2);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => (
        <AbsoluteFill>
          <PolarMap f={f} soviet={tw(f, [10, 26], [0.1, 0.9])} labels={0} zoom={1.35 + 0.10 * (f / n)} fy={300} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0.1) 30%, rgba(5,8,12,0.88) 58%)'}} />
          <Icon name="calendar" f={f} on={1} x={500} y={760} s={1.9} />
          <Key f={f} on={3} y={1060} size={118} num>سبتمبر</Key>
          <Key f={f} on={Math.round(n * 0.45)} y={1260} size={230} num color={C.gold}>1983</Key>
        </AbsoluteFill>
      )],
      [c1 - 2, (f, n) => <Watcher f={f} n={n} />],
      [one, (f, n) => (
        <AbsoluteFill>
          <PolarMap f={f} soviet={0.9} us={1} arcs={[tw(f, [2, n + 14], [0, 0.9], (t) => t)]} zoom={1 + 0.05 * (f / n)} />
          <Key f={f} on={3} y={250} size={110} num>صاروخ واحد</Key>
          <Icon name="missile" f={f} on={4} x={790} y={700} s={1.35} />
        </AbsoluteFill>
      )],
      [five - 1, (f, n) => (
        <AbsoluteFill>
          <PolarMap f={f} soviet={0.9} us={1} labels={0} zoom={1.10 + 0.05 * (f / n)} arcs={[0.72, 0, 0, 0, 0].map((a, i) => (i ? tw(f, [i * 3 - 2, i * 3 + 20], [0, 0.66 - i * 0.03], easeOut) : a + f * 0.002))} />
          <Key f={f} on={1} x={790} y={700} size={400} num color={C.ivory}>5</Key>
        </AbsoluteFill>
      )],
    ]} />
  );
};

// ------------------------------------------------------------------ the man, the button he does not have, the phone he has
export const PtMan: React.FC<SceneProps> = (p) => {
  const name = inside(p, 0, 0.45), btn = at(p, 1), ph = at(p, 2);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => <AbsoluteFill><BakedRoom shot="wide" mode="3d" cold={1.15} alarm={0.62 * beat(f)} move={{zoom: 0.15 + 0.75 * (f / n), x: -0.42 + 0.34 * (f / n), y: 0.1}} /><Low /><Icon name="cap" f={f} on={5} x={500} y={1360} s={1.7} /></AbsoluteFill>],
      [name, (f, n) => (
        <AbsoluteFill>
          <BakedRoom shot="back" cold={0.95} alarm={0.55 * beat(f + 40)} word="" move={push(f, n, 1.04, 1.09, -0.015)} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0) 48%, rgba(5,8,12,0.80) 68%)'}} />
          <Icon name="board" f={f} on={5} x={500} y={1120} s={1.15} />
          <Key f={f} on={2} y={1290} size={92}>ستانيسلاف بيتروف</Key>
          {f >= 5 && <div style={{position: 'absolute', left: 70, right: 150, top: 1370, textAlign: 'center', fontFamily: FONT.latin, fontWeight: 600, fontSize: 44, color: C.silver, textShadow: '0 2px 12px rgba(0,0,0,.6)'}}>(Stanislav Petrov)</div>}
        </AbsoluteFill>
      )],
      [btn - 2, (f, n) => {
        const cut = Math.round(n * 0.42);
        return (
          <Field y={40}>
            <Svg>
              <g transform={`translate(540 830) scale(${1.02 + 0.06 * (f / n)})`}>
                <rect x={-300} y={-300} width={600} height={600} rx={34} fill="#141D24" stroke="#3E505B" strokeWidth={6} />
                {[-1, 1].map((a) => [-1, 1].map((b) => <g key={`${a}${b}`}><circle cx={a * 262} cy={b * 262} r={15} fill="#26343D" stroke="#50646F" strokeWidth={3} /><path d={`M ${a * 262 - 9} ${b * 262 - 5} l 18 10`} stroke="#0B1116" strokeWidth={4} /></g>))}
                <circle r={196} fill="#0B1116" stroke="#50646F" strokeWidth={8} />
                <circle r={150} cy={10} fill="#1A0705" /><circle r={150} fill={f < cut ? '#8E2018' : '#39454C'} />
                <ellipse cx={-34} cy={-52} rx={74} ry={40} fill="#fff" opacity={0.08} />
              </g>
              {f >= cut && <path d="M 250 1120 L 830 540" stroke={C.ivory} strokeWidth={26} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - tw(f, [cut, cut + 5], [0, 1], easeOut)} />}
            </Svg>
            <Key f={f} on={1} y={330} size={128} color={f < cut ? C.ivory : K.steel}>زر الإطلاق</Key>
          </Field>
        );
      }],
      [ph - 2, (f, n) => (
        <AbsoluteFill>
          <BakedRoom shot="phone" cold={1.35} alarm={0.55 * beat(f)} move={push(f, n, 1.05, 1.12, 0, 0, 0.12)} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0.86) 0%, rgba(5,8,12,0) 40%)'}} />
          <Icon name="handset" f={f} on={5} x={500} y={330} s={1.3} />
          <Key f={f} on={2} y={560} size={170} color={C.gold}>هاتف</Key>
        </AbsoluteFill>
      )],
    ]} />
  );
};

// ------------------------------------------------------------------ the chain above him: the alarm climbs by itself
const LEVELS = [{t: 'هيئة الأركان', y: 400}, {t: 'قيادة الإنذار المبكر', y: 810}, {t: 'ضابط المناوبة', y: 1220}];
const Chain: React.FC<{climb: number; f: number; ask?: [number, number]; gone?: number; zoom?: number}> = ({climb, f, ask, gone = 0, zoom = 1}) => (
  <Field y={30}>
    <Svg>
      <g transform={`translate(540 ${800}) scale(${zoom}) translate(-540 -800)`}>
        {LEVELS.slice(0, 2).map((l, i) => {
          const y0 = LEVELS[i + 1].y - 112, y1 = l.y + 112, k = Math.min(1, Math.max(0, i === 1 ? climb * 2 : climb * 2 - 1));
          return (
            <g key={l.t}>
              <path d={`M 540 ${y0} V ${y1}`} stroke={K.line} strokeWidth={8} strokeDasharray={i === 0 ? '4 22' : undefined} strokeLinecap="round" />
              <path d={`M 540 ${y0} V ${y0 + (y1 - y0) * k}`} stroke={K.red} strokeWidth={12} strokeLinecap="round" opacity={k > 0 ? 1 : 0} />
              {k > 0 && k < 1 && <circle cx={540} cy={y0 + (y1 - y0) * k} r={18} fill={C.ivory} />}
            </g>
          );
        })}
        {LEVELS.map((l, i) => {
          const hot = i === 2 ? 1 : i === 1 ? (climb >= 0.5 ? 1 : 0) : climb >= 1 ? 1 : 0;
          return (
            <g key={l.t} opacity={i === 2 ? 1 - gone : 1}>
              <rect x={110} y={l.y - 108} width={860} height={216} rx={24} fill={hot ? '#2A0F0E' : '#121B22'} stroke={hot ? K.red : '#42545F'} strokeWidth={6} />
              <IconG name={(['staff', 'radar', 'cap'] as const)[i]} f={f} on={ask ? 0 : [Math.round(6 + 30), 16, 2][i]} x={856} y={l.y} s={0.72} />
              <text x={ask && i < 2 ? 510 : 460} y={l.y + 4} textAnchor="middle" dominantBaseline="central" direction="rtl" fontFamily={FONT.display} fontWeight={700} fontSize={i === 1 ? (ask ? 62 : 74) : 84} fill={C.ivory}>{l.t}</text>
              {ask && i < 2 && <text x={190} y={l.y + 6} textAnchor="middle" dominantBaseline="central" fontFamily={FONT.display} fontWeight={700} fontSize={130} fill={C.gold} opacity={fadeIn(f, ask[1 - i], 3)}>؟</text>}
            </g>
          );
        })}
      </g>
    </Svg>
  </Field>
);
export const PtChain: React.FC<SceneProps> = (p) => (
  <Cuts dur={p.dur} shots={[
    [0, (f, n) => <Chain f={f} climb={tw(f, [Math.round(n * 0.18), Math.round(n * 0.86)], [0, 1], (t) => t)} zoom={1.06 - 0.05 * (f / n)} />],
    [at(p, 1) - 2, (f, n) => (
      <AbsoluteFill>
        <BakedRoom shot="desk" cold={1.1} alarm={0.75 * beat(f)} word="" move={push(f, n, 1.04, 1.13, 0, -0.01, 0.35)} />
        <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0.62) 0%, rgba(5,8,12,0) 34%)'}} />
        <Icon name="ask" f={f} on={2} x={500} y={330} s={1.35} />
        <Key f={f} on={Math.round(n * 0.18)} y={560} size={140}>ماذا يُبلّغ؟</Key>
      </AbsoluteFill>
    )],
  ]} />
);

// ------------------------------------------------------------------ the check: a cold instrument screen
export const PtCheck: React.FC<SceneProps> = (p) => {
  const none = at(p, 1), rows = ['الأجهزة', 'البرمجيات'];
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => (
        <Field y={44} glow="rgba(96,130,140,0.34)">
          <AbsoluteFill style={{scale: String(1.0 + 0.05 * (f / n))}}>
            <Svg>
              <rect x={130} y={470} width={820} height={720} rx={70} fill="#0A1318" stroke="#3D505B" strokeWidth={10} />
              <rect x={170} y={510} width={740} height={640} rx={46} fill="#0E1C22" />
              {rows.map((r, i) => {
                const on = Math.round(n * (0.16 + i * 0.36)), y = 690 + i * 240, k = tw(f, [on, on + 12], [0, 1], (t) => t);
                return (
                  <g key={r}>
                    <IconG name={i ? 'tape' : 'chip'} f={f} on={Math.max(0, on - 5)} x={792} y={y - 40} s={0.62} />
                    <text x={700} y={y - 26} textAnchor="start" direction="rtl" fontFamily={FONT.arabic} fontWeight={700} fontSize={84} fill={K.pale}>{r}</text>
                    <rect x={230} y={y + 34} width={620} height={16} fill="#1C2F37" /><rect x={850 - 620 * k} y={y + 34} width={620 * k} height={16} fill={K.pale} />
                    {k >= 1 && <path d={`M 238 ${y - 58} l 26 28 l 52 -62`} fill="none" stroke={C.ivory} strokeWidth={15} strokeLinecap="round" strokeLinejoin="round" />}
                  </g>
                );
              })}
              {Array.from({length: 80}).map((_, i) => <rect key={i} x={170} y={510 + i * 8} width={740} height={3} fill="#000" opacity={0.20} />)}
              <rect x={170} y={510 + ((f * 9) % 640)} width={740} height={26} fill={K.pale} opacity={0.05} />
            </Svg>
          </AbsoluteFill>
        </Field>
      )],
      [none - 2, (f, n) => (
        <AbsoluteFill>
          <BakedRoom shot="scope" cold={1.25} alarm={0.6 * beat(f)} word="" move={push(f, n, 1.05, 1.12, 0.012, 0, 0.2)} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0.72) 0%, rgba(5,8,12,0) 46%)'}} />
          <Icon name="gear" f={f} on={0} x={500} y={330} s={1.35} />
          <Key f={f} on={1} y={580} size={200}>لا عطل</Key>
        </AbsoluteFill>
      )],
    ]} />
  );
};

// ------------------------------------------------------------------ the number that did not fit
const COLS = 26, ROWS = 46, LIT = new Set([15 * COLS + 9, 19 * COLS + 15, 22 * COLS + 7, 25 * COLS + 17, 28 * COLS + 11]);
export const PtDoubt: React.FC<SceneProps> = (p) => {
  const c1 = at(p, 1), only = inside(p, 1, 0.55);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => <Field y={42} glow="rgba(94,18,13,0.55)"><Key f={f} on={0} y={700} size={760 + f * 1.6} num>5</Key>
        {[0, 1, 2, 3, 4].map((i) => <Icon key={i} name="missile" f={f} on={2 + i * 2} x={180 + i * 165} y={1150} s={0.86} />)}
        <Key f={f} on={inside(p, 0, 0.62)} y={1390} size={180} color={C.gold}>فقط؟</Key>
        <AbsoluteFill style={{opacity: 0.10 * (n > 0 ? 1 : 0), background: 'repeating-linear-gradient(0deg, #000 0 4px, transparent 4px 12px)'}} /></Field>],
      // pull back: five lit silos among a field that stays dark (an idea, not a count)
      [c1 - 2, (f, n) => {
        const z = keys(f, [[0, 3.1], [Math.round(n * 0.8), 1.0], [n, 0.98]], easeOut);
        return (
          <Field y={45} glow="rgba(60,84,98,0.32)">
            <Svg>
              <g transform={`translate(540 860) scale(${z}) translate(-540 -860)`}>
                {Array.from({length: COLS * ROWS}).map((_, i) => {
                  const x = 40 + (i % COLS) * 40 + (Math.floor(i / COLS) % 2) * 20, y = 30 + Math.floor(i / COLS) * 41, lit = LIT.has(i);
                  return lit ? <IconG key={i} name="missile" f={f} x={x} y={y} s={0.40} /> : <g key={i}><circle cx={x} cy={y} r={11} fill={lit ? K.red : '#0E171D'} stroke={lit ? '#F0B7A8' : '#33454F'} strokeWidth={2.4} />
                    {lit && <circle cx={x} cy={y} r={20 + 3 * Math.sin(f * 0.35)} fill="none" stroke={K.red} strokeWidth={3} opacity={0.7} />}</g>;
                })}
              </g>
            </Svg>
          </Field>
        );
      }],
      [only, (f, n) => (
        <AbsoluteFill>
          <BakedRoom shot="back" cold={0.8} alarm={0.95 * beat(f)} move={push(f, n, 1.10, 1.20, 0, 0, 0.35)} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0) 50%, rgba(5,8,12,0.82) 70%)'}} />
          <Icon name="trefoil" f={f} on={2} x={500} y={1170} s={1.3} />
          <Key f={f} on={Math.round(n * 0.38)} y={1400} size={160} color={C.gold}>هكذا؟</Key>
        </AbsoluteFill>
      )],
    ]} />
  );
};

// ------------------------------------------------------------------ the decision: the cradle empties, the alarm stops
export const PtDecision: React.FC<SceneProps> = (p) => {
  const up = inside(p, 0, 0.36), off = at(p, 1) - 15, doubt = at(p, 2);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => <BakedRoom shot="phone" cold={1.1} alarm={0.95 * beat(f)} move={push(f, n, 1.05, 1.10, 0, 0, 0.12)} />],
      [up, (f, n) => <AbsoluteFill><BakedRoom shot="phone_up" cold={1.1} alarm={0.95 * beat(f + up)} move={push(f, n, 1.12, 1.16, 0, 0, 0.12)} /><AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0.86) 0%, rgba(5,8,12,0) 40%)'}} /><Icon name="handset" f={f} on={1} x={500} y={360} s={1.6} /></AbsoluteFill>],
      [off, (f, n) => ( // the red dies in two frames with the siren
        <AbsoluteFill>
          <BakedRoom shot="back" cold={tw(f, [0, 10], [0.7, 2.7])} alarm={f < 2 ? 0.4 : 0} word=":maps" wordOn={tw(f, [4, 12], [0, 0.8])} move={push(f, n, 1.03, 1.07)} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0) 50%, rgba(5,8,12,0.80) 70%)'}} />
          <Icon name="bellOff" f={f} on={16} x={500} y={1130} s={1.35} />
          <Key f={f} on={16} y={1360} size={160} color={C.gold}>إنذار كاذب</Key>
        </AbsoluteFill>
      )],
      [doubt - 4, (f, n) => <AbsoluteFill><BakedRoom shot="low" cold={2.4} alarm={0} word=":maps" wordOn={0.8} move={push(f, n, 1.03, 1.10, 0.01, 0, 0.6)} /><Low /><Icon name="scales" f={f} on={4} x={500} y={1340} s={1.6} /></AbsoluteFill>],
    ]} />
  );
};

// ------------------------------------------------------------------ twenty-three minutes
export const PtWait: React.FC<SceneProps> = (p) => {
  const nothing = at(p, 1);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => {
        const k = tw(f, [4, n - 8], [0, 1], (t) => t * t * (3 - 2 * t)), a = k * (23 / 60) * 2 * Math.PI, R = 330;
        const end = [540 + R * Math.sin(a), 800 - R * Math.cos(a)];
        return (
          <Field y={42}>
            <Svg>
              <circle cx={540} cy={800} r={420} fill="#0C141A" stroke="#4A5E69" strokeWidth={12} />
              {a > 0.01 && <path d={`M 540 800 L 540 ${800 - R} A ${R} ${R} 0 0 1 ${end[0]} ${end[1]} Z`} fill={K.pale} opacity={0.16} />}
              {Array.from({length: 60}).map((_, i) => {
                const t = (i / 60) * 2 * Math.PI, l = i % 5 ? 20 : 46;
                return <path key={i} d={`M ${540 + 390 * Math.sin(t)} ${800 - 390 * Math.cos(t)} L ${540 + (390 - l) * Math.sin(t)} ${800 - (390 - l) * Math.cos(t)}`} stroke={i <= k * 23 ? C.ivory : '#475A65'} strokeWidth={i % 5 ? 5 : 10} strokeLinecap="round" />;
              })}
              <path d={`M 540 800 L ${540 + 350 * Math.sin(a)} ${800 - 350 * Math.cos(a)}`} stroke={C.ivory} strokeWidth={13} strokeLinecap="round" />
              <circle cx={540} cy={800} r={20} fill={C.ivory} />
            </Svg>
            <Key f={f} on={11} y={1330} x={520} size={130} num><span style={{color: C.gold}}>{Math.max(3, Math.round(k * 23))}</span> {Math.round(k * 23) > 10 ? 'دقيقة' : 'دقائق'}</Key>
          </Field>
        );
      }],
      [nothing - 8, (f, n) => <AbsoluteFill><PolarMap f={f} soviet={0.9} us={0.8} labels={0} zoom={1.08 + 0.04 * (f / n)} arcs={[0.95, 0.9, 0.92, 0.88, 0.9]} back={tw(f, [3, Math.round(n * 0.55)], [0, 1], easeIn)} /><Icon name="sweep" f={f} on={8} x={540} y={900} s={2.1} /></AbsoluteFill>],
    ]} />
  );
};

// ------------------------------------------------------------------ what it really was
const GLINT = [[330, 1010], [520, 900], [690, 985], [600, 1130], [820, 890]];
const Limb: React.FC<{f: number; n: number; red?: boolean}> = ({f, n, red}) => {
  const k = f / n;
  return (
    <AbsoluteFill style={{background: '#04070B', overflow: 'hidden'}}>
      {!red && <AbsoluteFill style={{scale: String(1.02 + 0.03 * k), background: 'radial-gradient(56% 18% at 50% 27.5%, rgba(255,226,180,0.85) 0%, rgba(214,150,96,0.42) 26%, rgba(90,110,130,0.18) 62%, rgba(4,7,11,0) 100%)'}} />}
      <AbsoluteFill style={{scale: String(1.04 + 0.10 * k), translate: `0 ${-10 * k}px`}}>
        <Img src={staticFile('projects/petrov/clouds.png')} style={{position: 'absolute', left: -108, top: -120, width: 1296, height: 2304,
          filter: red ? 'grayscale(1) brightness(0.40) contrast(1.15)' : 'brightness(1.05) contrast(1.12) saturate(1.1)'}} />
        {red && <AbsoluteFill style={{background: 'rgba(94,18,13,0.30)', mixBlendMode: 'screen'}} />}
        <Svg>
          <defs><radialGradient id="gl"><stop offset="0" stopColor="#FFF3DC" /><stop offset="0.16" stopColor="#FFD9A0" stopOpacity="0.95" /><stop offset="0.5" stopColor="#F2B070" stopOpacity="0.28" /><stop offset="1" stopColor="#F2B070" stopOpacity="0" /></radialGradient></defs>
          {GLINT.map(([x, y], i) => red ? (
            <g key={i} opacity={f >= i * 2 ? 1 : 0}>
              <circle cx={x} cy={y} r={15} fill={K.red} /><path d={`M ${x - 46} ${y - 22} v -24 h 24 M ${x + 46} ${y - 22} v -24 h -24 M ${x - 46} ${y + 22} v 24 h 24 M ${x + 46} ${y + 22} v 24 h -24`} fill="none" stroke={K.red} strokeWidth={6} />
            </g>
          ) : <ellipse key={i} cx={x} cy={y} rx={118 + 16 * Math.sin(f * 0.13 + i * 2)} ry={40 + 5 * Math.sin(f * 0.17 + i)} fill="url(#gl)" />)}
        </Svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
export const PtReveal: React.FC<SceneProps> = (p) => {
  const real = at(p, 1), cl = inside(p, 1, 0.62);
  return (
    <Cuts dur={p.dur} shots={[
      [0, (f, n) => <AbsoluteFill><Limb f={f} n={n} red /><Icon name="eye" f={f} on={3} x={500} y={400} s={1.6} /></AbsoluteFill>],
      [real - 2, (f, n) => <AbsoluteFill><Limb f={f} n={n * 1.5} /><Icon name="sunCloud" f={f} on={Math.round(n * 0.2)} x={500} y={330} s={1.4} /><Key f={f} on={Math.round(n * 0.35)} y={560} size={140} color={C.gold}>ضوء الشمس</Key></AbsoluteFill>],
      [cl, (f, n) => <AbsoluteFill><AbsoluteFill style={{scale: '1.9', transformOrigin: '56% 50%'}}><Limb f={f + 30} n={n * 3} /></AbsoluteFill><Icon name="missileOff" f={f} on={2} x={500} y={420} s={1.6} /></AbsoluteFill>],
    ]} />
  );
};

// ------------------------------------------------------------------ the fair part
export const PtNuance: React.FC<SceneProps> = (p) => (
  <Cuts dur={p.dur} shots={[
    [0, (f, n) => <Chain f={f} climb={0} ask={[inside(p, 0, 0.32), inside(p, 0, 0.58)]} gone={0.88 * tw(f, [inside(p, 0, 0.80), inside(p, 0, 0.80) + 5], [0, 1])} zoom={1.0 + 0.07 * (f / n)} />],
    [at(p, 1) - 2, (f, n) => (
      <AbsoluteFill>
        <BakedRoom shot="wide" mode="3d" cold={1.9} alarm={0} word=":maps" wordOn={0.8} move={{zoom: 0.9 - 0.55 * (f / n), x: 0.12, y: 0.08}} />
        <Low />
        <Icon name="eyeOff" f={f} on={4} x={500} y={1190} s={1.4} />
        <Key f={f} on={Math.round(n * 0.4)} y={1390} size={130}>لم يكن يعلم</Key>
      </AbsoluteFill>
    )],
  ]} />
);

// ------------------------------------------------------------------ the same phone, another meaning; its alert ring becomes NFQ's ring
export const PtQuestion: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const q = at(p, 1), end = endOf(p, p.cues.length - 1);
  const k = tw(f, [end - 4, p.dur - 4], [0, 1], easeOut);           // the glass goes dark, the mark's circle opens into the ring
  const r = ALERT.r + (RING.d / 2 + 16 - ALERT.r) * k, y = ALERT.y + (RING.y - ALERT.y) * k;
  // the glass dims but never goes black (the pause before the outro has no blackout); it leaves only as the outro starts
  const dim = tw(f, [end - 2, end + 10], [0, 0.62]) + tw(f, [p.dur - 6, p.dur - 1], [0, 0.38]);
  const mix = `rgb(${[210, 42, 30].map((v, i) => Math.round(v + ([197, 137, 83][i] - v) * k)).join(',')})`;
  return (
    <AbsoluteFill style={{background: B.void}}>
      <AbsoluteFill style={{opacity: 1 - dim}}><Field /></AbsoluteFill>
      <AbsoluteFill style={{scale: String(1.24 - 0.24 * Math.min(1, f / end)), transformOrigin: `${ALERT.x}px ${ALERT.y}px`}}>
        <AbsoluteFill style={{opacity: 1 - dim}}><Handset f={f} shake={f < 9 ? 1 : 0} card={1} title="تنبيه" ink={1 - tw(f, [end - 8, end - 3], [0, 1])}><g /></Handset></AbsoluteFill>
      </AbsoluteFill>
      <AbsoluteFill style={{opacity: k, background: `radial-gradient(420px 420px at ${ALERT.x}px ${y}px, rgba(197,137,83,0.30), rgba(197,137,83,0))`}} />
      <Svg><AlertMark x={ALERT.x} y={y} r={r * (1.24 - 0.24 * Math.min(1, f / end))} color={mix} mark={1 - tw(f, [end - 6, end + 2], [0, 1])} fill={1 - tw(f, [end - 6, end + 6], [0, 1])} /></Svg>
      <div style={{opacity: 1 - dim}}>
        {f < q && <Key f={f} on={2} y={1130} x={540} size={104} color={C.gold}>اليوم</Key>}
        <Key f={f} on={q} y={1090} x={540} size={116} color={C.gold}>هل تصدقها؟</Key>
        <Icon name="yes" f={f} on={q + 8} x={690} y={1330} s={0.95} />
        <Icon name="no" f={f} on={q + 16} x={390} y={1330} s={0.95} />
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ cover
export const PtCoverArt: React.FC = () => (
  <AbsoluteFill>
    <BakedRoom shot="back" cold={0.9} alarm={0.95} move={{zoom: 1.05}} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,8,12,0) 48%, rgba(5,8,12,0.86) 68%)'}} />
    <div style={{...TITLE2, position: 'absolute', top: 1230, left: 70, right: 150, textAlign: 'center', fontSize: 132, lineHeight: 1.2}}>لم يصدّق<br /><span style={{color: C.gold}}>الشاشة</span></div>
  </AbsoluteFill>
);
