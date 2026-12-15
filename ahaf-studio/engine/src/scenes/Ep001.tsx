// EP.001 Ever Given: canal aerials, ship growth, chokepoint map, supply domino, paradox, generic CTA question.
// Text rule: every word sits on its own plate or clear space, inside the safe area, above the captions band.
import React, {useMemo} from 'react';
import {AbsoluteFill, random, useCurrentFrame} from 'remotion';
import {C, FONT, SAFE} from '../theme';
import {draw, easeOut, fadeIn, fadeOut, keys, pop, tw} from '../lib/anim';
import {NoirBg, Svg} from '../library/Stage';
import {Spotlight} from '../library/Harbor';
import {useRegion, RegionMap, lineD, LANES} from '../library/Maps';
import {CanalTop, DredgerTop, Dust, EverGivenTop, ExcavatorTop, ShipTop, TugTop} from '../library/Canal';
import {EverGivenSide, ShipIdealX, ShipModern} from '../library/Vehicles';
import {DelayClock, Factory, QuayCrane, StoreShelf, TruckModern, Warehouse} from '../library/Supply';
import {at, cam, SceneProps} from './types';
import {CAST, Figure, POSES, posesAt} from '../library/Figure';

type LonLat = [number, number];
const TOP = SAFE.top + 20; // first text line below the watermark

// ------------------------------------------------------------------ shared text plates
const Plate: React.FC<{x: number; y: number; o?: number; size?: number; color?: string; latin?: boolean; anchor?: 'center' | 'right' | 'left';
  bg?: string; children: React.ReactNode; weight?: number}> = ({x, y, o = 1, size = 44, color = C.paper, latin, anchor = 'center', bg = 'rgba(18,16,14,0.82)', children, weight}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: o,
    translate: anchor === 'center' ? '-50% 0' : anchor === 'right' ? '-100% 0' : '0 0',
    background: bg, padding: `${size * 0.18}px ${size * 0.45}px ${size * 0.26}px`, borderRadius: 14, whiteSpace: 'nowrap',
    fontFamily: latin ? FONT.latin : FONT.display, fontWeight: weight ?? (latin ? 800 : 700), fontSize: size, color,
    direction: latin ? 'ltr' : 'rtl', lineHeight: 1.25}}>{children}</div>
);

/** "Illustration" tag (policy: a drawn reconstruction is never presented as footage). Top-right, inside the safe area. */
const Tag: React.FC<{text: string; o?: number}> = ({text, o = 1}) => (
  <div style={{position: 'absolute', right: SAFE.right, top: 98, opacity: o * 0.9, direction: 'rtl', fontFamily: FONT.display,
    fontWeight: 700, fontSize: 26, color: '#E9E4D8', background: 'rgba(18,16,14,0.7)', padding: '4px 14px 6px', borderRadius: 10,
    border: '2px solid rgba(207,205,199,0.35)'}}>{text}</div>
);

const shake = (f: number, start: number, dur: number, amp: number) =>
  f >= start && f < start + dur ? {x: (random(`sx${f}`) - 0.5) * amp * (1 - (f - start) / dur), y: (random(`sy${f}`) - 0.5) * amp * (1 - (f - start) / dur)} : {x: 0, y: 0};

// Ever Given wedged at km 151: canal centred on x 540 (width 520 px = about 240 m at this scale), bow in the east bank.
const CAN_W = 520, SHIP_L = 860, WEDGE = -50, SX = 540, SY = 820;
const BOW: [number, number] = [SX + (SHIP_L / 2) * Math.cos((WEDGE * Math.PI) / 180), SY + (SHIP_L / 2) * Math.sin((WEDGE * Math.PI) / 180)];
const STERN: [number, number] = [2 * SX - BOW[0], 2 * SY - BOW[1]];

// ------------------------------------------------------------------ s01 hook: the wedged giant, 400 M$ an hour
export const CanalHook: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c4 = at(p, 4);
  // founder brief: open on the wide aerial (the giant across the canal), then a slow push toward the ship
  const z = keys(f, [[0, 1.0], [p.dur, 1.24]]);
  const fx = 540, fy = keys(f, [[0, 860], [p.dur, 830]]);
  const n = Math.round(tw(f, [2, 34], [0, 400], easeOut));
  const dim = tw(f, [c4 - 4, c4 + 14], [0, 0.3]);
  return (
    <AbsoluteFill style={{background: '#D9BE8C'}}>
      <Svg>
        <g transform={cam(z, fx, fy)}>
          <CanalTop w={CAN_W} f={f} id="hk" />
          <g transform={`translate(${BOW[0] + 34},${BOW[1] + 26})`}><ExcavatorTop L={22} swing={180 + Math.sin(f / 8) * 22} reach={0.9 + Math.sin(f / 8) * 0.1} /></g>
          <line x1={STERN[0] + 40} y1={STERN[1] - 20} x2={360} y2={1250} stroke="#2A2A28" strokeWidth={2} />
          <g transform="translate(372,1262) rotate(-115)"><TugTop L={66} /></g>
          <g transform={`translate(${SX},${SY}) rotate(${WEDGE})`}><EverGivenTop L={SHIP_L} /></g>
        </g>
        <rect width={1080} height={1920} fill={`rgba(5,6,8,${dim})`} />
      </Svg>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.72) 0%, rgba(5,6,8,0.35) 22%, rgba(5,6,8,0) 34%)'}} />
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center'}}>
        <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 112, color: C.glow, letterSpacing: 2, direction: 'ltr',
          textShadow: '0 6px 24px rgba(0,0,0,0.6)'}}>{`${(n * 1e6).toLocaleString('en-US')} $`}</div>
        <div style={{display: 'inline-block', marginTop: 8, fontFamily: FONT.display, fontWeight: 700, fontSize: 64, color: C.paper,
          direction: 'rtl', opacity: fadeIn(f, c1 - 2, 6), background: 'rgba(18,16,14,0.72)', padding: '4px 30px 10px', borderRadius: 14}}>كل ساعة</div>
      </div>
      <Plate x={540} y={TOP + 270} o={fadeIn(f, c2, 8)} size={34} color="#E9E4D8">قيمة تقديرية للتجارة المتأخرة · ليست خسائر</Plate>
      <Tag text="رسم توضيحي" o={fadeIn(f, 20, 10)} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s02 ship growth: bigger ship, cheaper box
export const ShipGrowth: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3), c4 = at(p, 4), c5 = at(p, 5);
  const K = 2.3; // px per metre, same scale for every hull
  const X0 = 80;
  const grow = (start: number) => tw(f, [start, start + 14], [0, 1], easeOut);
  const row = (y: number, start: number, node: React.ReactNode) => (
    <g transform={`translate(${X0},${y}) scale(${grow(start)},1)`} opacity={fadeIn(f, start, 5)}>{node}</g>
  );
  const arrow = (x: number, up: boolean, start: number, color: string) => {
    const s = pop(f, start, 12);
    return (
      <g transform={`translate(${x},320) scale(${s})`}>
        <path d={up ? 'M 0 -60 L 38 -10 L 14 -10 L 14 58 L -14 58 L -14 -10 L -38 -10 Z' : 'M 0 60 L 38 10 L 14 10 L 14 -58 L -14 -58 L -14 10 L -38 10 Z'}
          fill={color} stroke={C.ink} strokeWidth={4} strokeLinejoin="round" />
      </g>
    );
  };
  return (
    <AbsoluteFill>
      <NoirBg />
      <Svg>
        <rect x={SAFE.left} y={TOP - 10} width={1080 - SAFE.left - SAFE.right} height={330} rx={22} fill="rgba(18,16,14,0.6)" stroke="rgba(197,137,83,0.25)" strokeWidth={2} />
        {arrow(700, true, c1, C.green)}
        {arrow(300, false, c2, C.amber)}
        <g opacity={fadeIn(f, 2, 8)}>
          <Figure f={f} x={540} y={TOP + 308} scale={0.6} seed="exec" outfit={CAST.executive} facing={f < c2 ? 1 : -1}
            pose={posesAt(f, [[0, POSES.stand], [8, POSES.present], [c1, POSES.point], [c2 - 2, POSES.present], [c2 + 4, POSES.point], [c3, POSES.hips]])}
            expr={f < c3 ? 'talk' : 'thinking'} look={f < c2 ? 0.3 : -0.3} />
        </g>
        {[600, 860, 1140].map((y) => <line key={y} x1={X0 - 20} x2={1000} y1={y + 2} y2={y + 2} stroke="rgba(197,137,83,0.35)" strokeWidth={3} />)}
        {row(600, c1 - 4, <ShipIdealX L={160 * K} />)}
        {row(860, c1 + 8, <ShipModern L={300 * K} tiers={6} seed="gen2" />)}
        {row(1140, c3, <EverGivenSide L={400 * K} reveal={tw(f, [c3 + 6, c5 + 8], [0.25, 1])} />)}
        <g opacity={fadeIn(f, c4 - 2, 6)}>
          <line x1={X0} x2={X0 + 400 * K} y1={1180} y2={1180} stroke={C.silver} strokeWidth={4} />
          {[0, 100, 200, 300, 400].map((m) => (
            <g key={m}>
              <line x1={X0 + m * K} x2={X0 + m * K} y1={1168} y2={1192} stroke={C.silver} strokeWidth={4} />
              {m < 400 && <text x={X0 + m * K} y={1222} fill={C.silverDim} fontFamily={FONT.latin} fontWeight={700} fontSize={24} textAnchor="middle">{m}</text>}
            </g>
          ))}
        </g>
      </Svg>
      <Plate x={700} y={TOP + 230} o={fadeIn(f, c1 + 4, 6)} size={34} bg="rgba(0,0,0,0)">حجم السفينة</Plate>
      <Plate x={300} y={TOP + 230} o={fadeIn(f, c2 + 4, 6)} size={34} bg="rgba(0,0,0,0)">كلفة الحاوية</Plate>
      <Plate x={540} y={TOP + 14} o={fadeIn(f, c2 + 10, 8)} size={28} color={C.silverDim} bg="rgba(0,0,0,0)">ضعف الحجم ≈ كلفة أقل بالثلث للحاوية · ITF/OECD</Plate>
      <Plate x={X0 + 160 * K + 30} y={540} o={fadeIn(f, c1 + 6, 6)} size={30} latin anchor="left" color={C.silver}>Ideal-X · 1956</Plate>
      <Plate x={930} y={1192} o={fadeIn(f, c4, 6)} size={30} latin anchor="right" color={C.glow}>400 m</Plate>
      <Plate x={930} y={900} o={fadeIn(f, c5, 6)} size={40} latin anchor="right" color={C.glow}>≈ 20,000 TEU</Plate>
      <Plate x={930} y={982} o={fadeIn(f, c3 + 4, 6)} size={30} latin anchor="right" color={C.silver} bg="rgba(0,0,0,0)">Ever Given</Plate>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s03 chokepoint map: Suez vs the Cape
const CAPE: LonLat[] = [[103.8, 1.3], [95, 5], [80, 5.5], [62, -4], [48, -20], [36, -33], [20, -35.6], [13, -30], [8, -12], [-5, 2],
  [-18, 12], [-18, 26], [-11, 38], [-8, 46], [-3, 49.2], [4.1, 51.95]];
const SUEZ_LANE: LonLat[] = LANES[0].pts.slice(3); // Singapore to Rotterdam through the Red Sea and Suez
const CHOKES: LonLat[] = [[100.6, 3.6], [43.4, 12.6], [32.55, 30.0], [-5.6, 35.95], [56.4, 26.5]];

const along = (pts: [number, number][], t: number): [number, number] => {
  const seg = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1]));
  let d = Math.max(0, Math.min(1, t)) * seg.reduce((a, b) => a + b, 0);
  for (let i = 0; i < seg.length; i++) {
    if (d <= seg[i]) return [pts[i][0] + ((pts[i + 1][0] - pts[i][0]) * d) / seg[i], pts[i][1] + ((pts[i + 1][1] - pts[i][1]) * d) / seg[i]];
    d -= seg[i];
  }
  return pts[pts.length - 1];
};

export const ChokepointMap: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3), c4 = at(p, 4), c5 = at(p, 5);
  const proj = useRegion([[-24, -40], [124, 58]], [[50, 230], [1030, 1180]]);
  const P = (ll: LonLat) => proj(ll) as [number, number];
  const suez = P([32.55, 30.0]);
  const z = keys(f, [[0, 1], [c1 - 6, 1], [c1 + 16, 4.4], [c3 - 8, 4.4], [c3 + 12, 1]], easeOut);
  const fx = keys(f, [[c1 - 6, 540], [c1 + 16, suez[0]], [c3 - 8, suez[0]], [c3 + 12, 540]], easeOut);
  const fy = keys(f, [[c1 - 6, 705], [c1 + 16, suez[1]], [c3 - 8, suez[1]], [c3 + 12, 705]], easeOut);
  const toScreen = (q: [number, number]) => [(q[0] - fx) * z + 540, (q[1] - fy) * z + 960];
  const capePx = useMemo(() => CAPE.map((ll) => proj(ll) as [number, number]), [proj]);
  const lbl = (ll: LonLat, text: string, o: number, dy = -34) => {
    const s = toScreen(P(ll));
    const w = text.length * 16 + 26; // keep the whole plate inside the safe area
    const x = Math.max(SAFE.left + w / 2, Math.min(1080 - SAFE.right - w / 2, s[0]));
    return <Plate x={x} y={s[1] + dy} o={o} size={26} latin color="#E9E4D8" bg="rgba(18,16,14,0.7)">{text}</Plate>;
  };
  const cont = (ll: LonLat, text: string) => {
    const s = toScreen(P(ll));
    return <Plate x={s[0]} y={s[1]} o={fadeIn(f, 4, 8) * (1 - tw(f, [c1 - 6, c1 + 4], [0, 1]) + tw(f, [c3, c3 + 10], [0, 1]))} size={32}
      color={C.silverDim} bg="rgba(0,0,0,0)">{text}</Plate>;
  };
  const sw = 6 / z;
  const tS = ((f * 0.006) % 1), tC = tw(f, [c4, c5 + 30], [0, 1]);
  const shipS = P(along(SUEZ_LANE.map((x) => x) as [number, number][], tS) as LonLat);
  const capeDot = along(capePx, tC);
  const sp = toScreen(suez);
  return (
    <AbsoluteFill style={{background: '#0F2230'}}>
      <Svg>
        <g transform={cam(z, fx, fy)}>
          <RegionMap proj={proj} land="#33433E" water="#0F2230" states={false} />
          <path d={lineD(proj, SUEZ_LANE)} fill="none" stroke={C.glow} strokeWidth={sw * 1.1} strokeLinecap="round" pathLength={1}
            strokeDasharray="1 1" strokeDashoffset={draw(f, 2, 30)} />
          <path d={lineD(proj, CAPE)} fill="none" stroke={C.ice} strokeWidth={sw} strokeLinecap="round" pathLength={1}
            strokeDasharray="1 1" strokeDashoffset={draw(f, c4, 40)} opacity={0.9} />
          {CHOKES.map((ll, i) => {
            const q = P(ll);
            const s = pop(f, 14 + i * 4, 10);
            return <circle key={i} cx={q[0]} cy={q[1]} r={(i === 2 ? 15 : 10) * s / Math.sqrt(z)} fill="none" stroke={i === 2 ? C.amber : C.ice}
              strokeWidth={sw * 0.8} opacity={i === 2 ? 1 : 0.7} />;
          })}
          <circle cx={shipS[0]} cy={shipS[1]} r={7 / z} fill={C.paper} opacity={tw(f, [10, 20], [0, 1]) * (1 - tw(f, [c4, c4 + 6], [0, 1]))} />
          {f >= c4 && <circle cx={capeDot[0]} cy={capeDot[1]} r={9 / z} fill={C.ice} stroke={C.ink} strokeWidth={2 / z} />}
        </g>
      </Svg>
      {cont([88, 44], 'آسيا')}
      {cont([20, 8], 'أفريقيا')}
      {cont([28, 51], 'أوروبا')}
      {lbl([121.5, 31.2], 'Shanghai', fadeIn(f, 4, 8) * (1 - tw(f, [c1 - 6, c1, ], [0, 1]) + tw(f, [c3, c3 + 10], [0, 1])))}
      {lbl([103.8, 1.3], 'Singapore', fadeIn(f, 8, 8) * (1 - tw(f, [c1 - 6, c1], [0, 1]) + tw(f, [c3, c3 + 10], [0, 1])), 22)}
      {lbl([4.1, 51.95], 'Rotterdam', fadeIn(f, 24, 8) * (1 - tw(f, [c1 - 6, c1], [0, 1]) + tw(f, [c3, c3 + 10], [0, 1])))}
      {/* Suez close-up texts: placed on plates beside the canal mark, never on the coastline labels */}
      <Plate x={sp[0] + 60} y={sp[1] - 150} o={fadeIn(f, c1 + 10, 8) * fadeOut(f, c3, 8)} size={46} anchor="left">قناة السويس</Plate>
      <Plate x={540} y={TOP + 10} o={fadeIn(f, c1 + 16, 8) * fadeOut(f, c3, 8)} size={36} latin color={C.amber}>Maritime Chokepoint</Plate>
      <Plate x={540} y={TOP + 84} o={fadeIn(f, c1 + 20, 8) * fadeOut(f, c3, 8)} size={34}>مضيق اختناق بحري</Plate>
      <Plate x={540} y={sp[1] + 80} o={fadeIn(f, c2, 8) * fadeOut(f, c3, 8)} size={58} color={C.glow}>≈ 12%</Plate>
      <Plate x={540} y={sp[1] + 176} o={fadeIn(f, c2 + 6, 8) * fadeOut(f, c3, 8)} size={32}>من تجارة العالم · Allianz</Plate>
      <Plate x={540} y={TOP + 10} o={fadeIn(f, c3 + 6, 8)} size={42} color={C.ice}>والبديل؟</Plate>
      <Plate x={300} y={900} o={fadeIn(f, c5, 8)} size={44} color={C.ice}>+ قرابة أسبوع</Plate>
      <Tag text="مسارات تقريبية" o={fadeIn(f, 6, 10)} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s04 the grounding (reconstruction)
export const CanalGrounding: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3), c4 = at(p, 4);
  const E = p.dur;
  const rf = E - 40; // refloat
  const rot = keys(f, [[0, -90], [c1, -88], [c2 + 8, WEDGE], [rf, WEDGE], [E - 6, -84]]);
  const sy = keys(f, [[0, 1560], [c1, 1080], [c2 + 8, SY], [rf, SY], [E, SY - 40]]);
  const z = keys(f, [[0, 0.92], [c2, 1], [c3, 1], [c3 + 22, 2.6], [c4 - 8, 2.6], [c4 + 14, 1]], easeOut);
  const fx = keys(f, [[c3, 540], [c3 + 22, BOW[0] - 20], [c4 - 8, BOW[0] - 20], [c4 + 14, 540]], easeOut);
  const fy = keys(f, [[0, 1320], [c1, 1080], [c2 + 8, 860], [c3, 860], [c3 + 22, BOW[1] + 30], [c4 - 8, BOW[1] + 30], [c4 + 14, 860]], easeOut);
  const sk = shake(f, c2 + 4, 12, 18);
  const dust = keys(f, [[c1 - 6, 0], [c1 + 10, 0.85], [c3, 0.7], [c3 + 20, 0.12], [E, 0.08]]);
  const work = tw(f, [c3, c3 + 14], [0, 1]);
  const dug = tw(f, [c3 + 10, rf], [0, 1]);
  const day = 1 + Math.floor(tw(f, [c3 + 6, c4], [0, 5.99]));
  const q = tw(f, [c4, c4 + 50], [0, 1], easeOut);
  const tug = (x0: number, y0: number, x1: number, y1: number, r: number, line: [number, number]) => {
    const x = x0 + (x1 - x0) * work, y = y0 + (y1 - y0) * work;
    return (
      <g opacity={work}>
        <line x1={x} y1={y} x2={line[0]} y2={line[1]} stroke="#2A2A28" strokeWidth={2.5} />
        <g transform={`translate(${x},${y}) rotate(${r})`}><TugTop L={64} /></g>
      </g>
    );
  };
  return (
    <AbsoluteFill style={{background: '#D9BE8C'}}>
      <Svg>
        <g transform={`translate(${sk.x},${sk.y}) ${cam(z, fx, fy)}`}>
          <CanalTop w={CAN_W} f={f} id="gr" dug={{x: BOW[0] - 8, y: BOW[1] + 6, r: 70, k: dug}} />
          <g opacity={work} transform={`translate(${BOW[0] + 34},${BOW[1] + 26})`}><ExcavatorTop L={22} swing={180 + Math.sin(f / 7) * 24} reach={0.9 + Math.sin(f / 7) * 0.1} /></g>
          <g opacity={work} transform={`translate(${660 - 80 * (1 - work)},430) rotate(21)`}><DredgerTop L={110} cut={f / 40} /></g>
          {tug(330, 1500, 360, 1262, -115, [STERN[0] + 40, STERN[1] - 20])}
          {tug(520, 1560, 470, 1300, -100, [STERN[0] + 70, STERN[1] - 40])}
          {tug(520, 180, 560, 330, 160, [BOW[0] - 60, BOW[1] - 10])}
          <g transform={`translate(${SX},${sy}) rotate(${rot})`}><EverGivenTop L={SHIP_L} /></g>
          <Dust f={f} o={dust} dir={200} id="gd" />
        </g>
      </Svg>
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.7) 0%, rgba(5,6,8,0.25) 24%, rgba(5,6,8,0) 34%)'}} />
      {/* top band: one message at a time (date, official account, days, queue, refloat) */}
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', opacity: fadeOut(f, c3 - 2, 8)}}>
        <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 52, color: C.paper, direction: 'rtl'}}>23 مارس</div>
        <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 120, color: C.glow, lineHeight: 1, letterSpacing: 4}}>2021</div>
      </div>
      <Plate x={540} y={TOP + 230} o={fadeIn(f, c1 + 4, 8) * fadeOut(f, c3 - 2, 8)} size={30}>حسب هيئة قناة السويس: رياح قوية وعاصفة ترابية</Plate>
      <Plate x={540} y={TOP + 290} o={fadeIn(f, c1 + 14, 8) * fadeOut(f, c3 - 2, 8)} size={26} color={C.silverDim}>وتناولت التحليلات عوامل أخرى</Plate>
      <Plate x={540} y={TOP + 20} o={fadeIn(f, c3 + 4, 6) * fadeOut(f, c4, 6)} size={54} color={C.glow}>{`اليوم ${day} من 6`}</Plate>
      <Plate x={540} y={TOP + 20} o={fadeIn(f, c4 + 2, 6) * fadeOut(f, rf, 6)} size={60} color={C.glow}>{`+${Math.round(q * 300)} سفينة تنتظر`}</Plate>
      <Plate x={540} y={TOP + 120} o={fadeIn(f, c4 + 10, 6) * fadeOut(f, rf, 6)} size={28} color={C.silverDim}>عند مداخل القناة · حسب الهيئة</Plate>
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', opacity: fadeIn(f, rf + 2, 6)}}>
        <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 52, color: C.paper, direction: 'rtl'}}>29 مارس · إعادة التعويم</div>
        <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 120, color: C.glow, lineHeight: 1, letterSpacing: 4}}>2021</div>
      </div>
      <Plate x={700} y={1060} o={fadeIn(f, c2 + 8, 6) * fadeOut(f, c3, 6)} size={34} latin anchor="left" color={C.paper}>Ever Given</Plate>
      <Tag text="إعادة بناء توضيحية" o={fadeIn(f, 10, 10)} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s05 supply chain domino + the 9.6 bn estimate
const LINKS: {name: string; x: number; y: number; node: (f: number) => React.ReactNode}[] = [
  {name: 'سفينة', x: 810, y: 330, node: () => <g transform="translate(-95,-10) scale(1)"><ShipModern L={190} tiers={4} seed="dm" /></g>},
  {name: 'ميناء', x: 540, y: 330, node: (f) => <QuayCrane busy={(Math.sin(f / 12) + 1) / 2} />},
  {name: 'مستودع', x: 270, y: 330, node: () => <Warehouse />},
  {name: 'مصنع', x: 270, y: 640, node: (f) => <Factory smoke={(f % 40) / 40} />},
  {name: 'شاحنة', x: 540, y: 640, node: () => <TruckModern />},
  {name: 'متجر', x: 810, y: 640, node: (f) => (
    <g>
      <g transform="translate(-26,0) scale(0.86)"><StoreShelf empty={0.45} /></g>
      <Figure f={f} x={74} y={2} scale={0.36} facing={-1} seed="shop" outfit={CAST.shopper} shadow={false}
        pose={posesAt(f, [[0, POSES.stand], [30, POSES.think], [70, POSES.shrug]])} expr="worried" look={-0.2} />
    </g>
  )},
];

export const SupplyDomino: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3), c4 = at(p, 4), c5 = at(p, 5);
  const hits = [4, c1, c1 + 10, c2, c2 + 8, c2 + 16];
  const up = tw(f, [c3 - 4, c3 + 12], [0, 1], easeOut);
  return (
    <AbsoluteFill>
      <NoirBg />
      <Svg>
        <g transform={`translate(0,${-40 * up}) scale(1)`} opacity={1 - up * 0.65}>
          {LINKS.slice(1).map((l, i) => {
            const a = LINKS[i];
            return <line key={i} x1={a.x} y1={a.y + 90} x2={l.x} y2={l.y + 90} stroke={C.amber} strokeWidth={5} pathLength={1}
              strokeDasharray="1 1" strokeDashoffset={draw(f, hits[i], 10)} opacity={0.8} />;
          })}
          {LINKS.map((l, i) => {
            const h = hits[i];
            const r = keys(f, [[h, 0], [h + 5, -10], [h + 14, 0]]);
            return (
              <g key={i} transform={`translate(${l.x},${l.y}) rotate(${r} 0 110) scale(${pop(f, h - 6, 10)})`}>
                <rect x={-118} y={-20} width={236} height={230} rx={22} fill="rgba(30,27,24,0.95)" stroke="rgba(197,137,83,0.4)" strokeWidth={3} />
                <g transform="translate(0,180)">{l.node(f)}</g>
                <g transform="translate(92,8)" opacity={fadeIn(f, h + 6, 6)}><DelayClock s={0.8} t={(f - h) / 60} /></g>
              </g>
            );
          })}
        </g>
      </Svg>
      {LINKS.map((l, i) => (
        <Plate key={i} x={l.x} y={l.y - 40 * up - 72} o={pop(f, hits[i] - 6, 10) * (1 - up)} size={30} bg="rgba(0,0,0,0)">{l.name}</Plate>
      ))}
      <div style={{position: 'absolute', top: 820, width: '100%', textAlign: 'center', direction: 'rtl', opacity: fadeIn(f, c3, 8),
        scale: String(tw(f, [c3, c3 + 10], [1.15, 1], easeOut))}}>
        <span style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 128, color: C.glow}}>9.6</span>
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 72, color: C.glow, marginRight: 22}}>مليار $ / يوم</span>
      </div>
      <Plate x={540} y={1000} o={fadeIn(f, c4, 8)} size={40}>قيمة بضائع تعطّل مرورها</Plate>
      <Plate x={540} y={1084} o={fadeIn(f, c5, 6)} size={44} color="#FFF8EA" bg={C.red}>ليست خسائر</Plate>
      <Plate x={540} y={1170} o={fadeIn(f, c3 + 10, 8)} size={24} color={C.silverDim} bg="rgba(0,0,0,0)">تقدير Lloyd&apos;s List (مارس 2021)</Plate>
      <Tag text="تسلسل توضيحي" o={fadeIn(f, 6, 10) * (1 - up)} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s06 the paradox: efficiency funnels into one neck
const NECK: [number, number] = [540, 820];
const bez = (a: number[], b: number[], c: number[], d: number[], t: number) => {
  const u = 1 - t;
  return [0, 1].map((k) => u * u * u * a[k] + 3 * u * u * t * b[k] + 3 * u * t * t * c[k] + t * t * t * d[k]) as [number, number];
};
const lanePt = (i: number, t: number): [number, number] => {
  const xs = 130 + i * 102.5, xe = 130 + i * 102.5;
  return t < 0.5 ? bez([xs, 530], [xs, 690], [540, 690], NECK, t * 2) : bez(NECK, [540, 950], [xe, 960], [xe, 1140], (t - 0.5) * 2);
};

export const ParadoxFunnel: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3);
  const B = c3 + 6; // the neck blocks
  const v = 0.0075;
  const dots: React.ReactNode[] = [];
  for (let i = 0; i < 9; i++) {
    for (let k = 0; k < 5; k++) {
      const phi = random(`pf${i}-${k}`) * 0.2 + k * 0.2;
      let t = (phi + f * v) % 1;
      if (f > B) {
        const tb = (phi + B * v) % 1;
        const free = tb + (f - B) * v;
        const queued = Math.floor(((tb * 10 + i) % 5));
        t = tb < 0.5 ? Math.min(free, 0.47 - queued * 0.045) : free;
        if (t > 1) continue;
      }
      const [x, y] = lanePt(i, t);
      const red = f > B && t < 0.5 && t >= 0.47 - 4 * 0.045 - 0.01 && Math.abs(t - (phi + f * v)) > 0.001;
      dots.push(<rect key={`${i}-${k}`} x={x - 13} y={y - 6} width={26} height={12} rx={6} fill={red ? '#D9774F' : C.ice} opacity={0.9} />);
    }
  }
  const tilt = keys(f, [[c3, 0], [c3 + 18, 14]], easeOut);
  return (
    <AbsoluteFill>
      <NoirBg />
      <Svg>
        {Array.from({length: 9}).map((_, i) => {
          const pts = Array.from({length: 41}).map((__, j) => lanePt(i, j / 40));
          return <path key={i} d={`M ${pts.map((q) => q.join(' ')).join(' L ')}`} fill="none" stroke="rgba(197,137,83,0.22)" strokeWidth={4}
            pathLength={1} strokeDasharray="1 1" strokeDashoffset={draw(f, 2 + i * 2, 24)} />;
        })}
        <circle cx={NECK[0]} cy={NECK[1]} r={56} fill="none" stroke={C.amber} strokeWidth={5} opacity={fadeIn(f, c2, 8)} />
        {dots}
        {f > B && <g transform={`translate(${NECK[0]},${NECK[1]}) scale(${pop(f, B, 10)})`}>
          <rect x={-46} y={-14} width={92} height={28} rx={8} fill={C.red} stroke={C.ink} strokeWidth={4} transform="rotate(-38)" />
        </g>}
        {/* balance: efficiency (right) vs fragility (left); tips toward fragility */}
        <g transform={`translate(540,${TOP + 190})`} opacity={fadeIn(f, c3, 8)}>
          <path d="M -24 60 L 0 10 L 24 60 Z" fill={C.silverDim} />
          <g transform={`rotate(${-tilt})`}>
            <line x1={-300} x2={300} y1={0} y2={0} stroke={C.silver} strokeWidth={8} strokeLinecap="round" />
            <circle cx={-300} cy={0} r={12} fill={C.red} />
            <circle cx={300} cy={0} r={12} fill={C.green} />
          </g>
        </g>
      </Svg>
      <Plate x={540} y={TOP} o={fadeIn(f, 2, 8)} size={50} color={C.glow} bg="rgba(0,0,0,0)">القصة وراء القصة</Plate>
      <div style={{position: 'absolute', top: TOP + 96, width: '100%', display: 'flex', justifyContent: 'center', gap: 18, direction: 'rtl',
        opacity: fadeOut(f, c3 + 2, 8)}}>
        {['سفن أكبر', 'طرق أقصر', 'كلفة أقل'].map((t, i) => (
          <div key={t} style={{opacity: fadeIn(f, c1 + i * 6, 6), fontFamily: FONT.display, fontWeight: 700, fontSize: 36, color: C.paper,
            background: 'rgba(30,27,24,0.95)', border: `3px solid ${C.green}`, padding: '6px 22px 10px', borderRadius: 30}}>{t}</div>
        ))}
      </div>
      <Plate x={470} y={NECK[1] - 30} o={fadeIn(f, c2 + 6, 8)} size={34} anchor="right" color={C.amber} bg="rgba(18,16,14,0.85)">ممرات قليلة</Plate>
      {/* the balance end labels sit under each end, clear of the beam */}
      <Plate x={540 + 300 * Math.cos((tilt * Math.PI) / 180)} y={TOP + 190 - 300 * Math.sin((tilt * Math.PI) / 180) + 30} o={fadeIn(f, c3 + 4, 8)} size={36} color={C.green} bg="rgba(18,16,14,0.85)">كفاءة</Plate>
      <Plate x={540 - 300 * Math.cos((tilt * Math.PI) / 180)} y={TOP + 190 + 300 * Math.sin((tilt * Math.PI) / 180) + 30} o={fadeIn(f, c3 + 4, 8)} size={36} color="#F08A6A" bg="rgba(18,16,14,0.85)">هشاشة</Plate>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s07 generic CTA question (texts from project.json onscreen)
export const Icon: React.FC<{kind: 'like' | 'comment' | 'bell' | 'film'; x: number; y: number; s: number}> = ({kind, x, y, s}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <circle r={62} fill={C.noir2} stroke={C.glow} strokeWidth={5} />
    {kind === 'like' && <path d="M -26 -2 h 12 v 34 h -12 z M -10 -2 l 14 -28 c 8 -2 12 4 10 12 l -4 12 h 22 c 6 0 10 6 8 12 l -8 22 c -2 4 -6 6 -10 6 h -32 z" fill={C.paper} />}
    {kind === 'comment' && <path d="M -32 -26 h 64 a 8 8 0 0 1 8 8 v 34 a 8 8 0 0 1 -8 8 h -34 l -18 16 v -16 h -12 a 8 8 0 0 1 -8 -8 v -34 a 8 8 0 0 1 8 -8 z" fill={C.paper} />}
    {kind === 'bell' && <path d="M 0 -34 c 18 0 28 14 28 30 v 18 l 8 10 h -72 l 8 -10 v -18 c 0 -16 10 -30 28 -30 z M -9 30 a 9 9 0 0 0 18 0 z" fill={C.paper} />}
    {kind === 'film' && <path d="M -34 -24 h 50 v 48 h -50 z M 16 -10 l 22 -14 v 48 l -22 -14 z" fill={C.paper} />}
  </g>
);

export const CtaQuestion: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const os = p.onscreen ?? [];
  const txt = (i: number) => os[i]?.text ?? '';
  const t = (i: number) => at(p, os[i]?.cue ?? i);
  const opt = (i: number, y: number, color: string) => (
    <div style={{position: 'absolute', left: SAFE.left + 60, right: SAFE.right + 60, top: y, opacity: fadeIn(f, t(i), 6),
      translate: `${tw(f, [t(i), t(i) + 10], [40, 0])}px 0`, background: '#FFF8EA', border: `5px solid ${C.ink}`, borderRadius: 22,
      padding: '16px 28px 20px', direction: 'rtl', fontFamily: FONT.display, fontWeight: 700, fontSize: 52, color: C.ink,
      display: 'flex', alignItems: 'center', gap: 22}}>
      <span style={{width: 30, height: 30, borderRadius: 15, background: color, flex: 'none', border: `4px solid ${C.ink}`}} />{txt(i)}
    </div>
  );
  return (
    <AbsoluteFill>
      <NoirBg grid={false} />
      <Svg>
        <Spotlight cx={540} cy={520} rx={460} ry={360} id="cq" opacity={0.18} />
        <Icon kind="comment" x={540} y={700} s={pop(f, at(p, 3), 10)} />
        {f >= t(4) && <>
          <Icon kind="like" x={380} y={1090} s={pop(f, t(4), 10)} />
          <Icon kind="bell" x={540} y={1090} s={pop(f, t(4) + 4, 10)} />
          <Icon kind="film" x={700} y={1090} s={pop(f, t(4) + 8, 10)} />
        </>}
      </Svg>
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', direction: 'rtl', fontFamily: FONT.display,
        fontWeight: 700, fontSize: 76, color: C.glow, opacity: fadeIn(f, t(0), 8)}}>{txt(0)}</div>
      {opt(1, TOP + 150, C.green)}
      {opt(2, TOP + 290, C.red)}
      <Plate x={540} y={790} o={fadeIn(f, at(p, 3) + 4, 6)} size={36}>اكتبوا رأيكم في التعليقات</Plate>
      <Plate x={540} y={890} o={fadeIn(f, t(3), 8)} size={40} color={C.paper} bg="rgba(30,27,24,0.95)">{txt(3)}</Plate>
      <Plate x={540} y={1180} o={fadeIn(f, t(4) + 10, 6)} size={30} color={C.silver} bg="rgba(0,0,0,0)">{txt(4)}</Plate>
    </AbsoluteFill>
  );
};
