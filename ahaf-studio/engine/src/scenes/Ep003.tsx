// EP.003 «كابلات الإنترنت تحت البحر» (projects/subsea-cables). Hybrid style (founder 2026-12-18): 2D maps, numbers and
// diagrams, and one 2.5D underwater world shared by the hook and the last beat (surface light, drifting particles, far
// ridge, sand, the cable), so the episode opens and closes in the same place. No 3D: the four questions of
// docs/hybrid-style.md §4 found 2.5D tells the same at a fraction of the render time.
// Type v2: Reem Kufi titles (TITLE2), El Messiri numbers (NUM2) and bands (BAND2), warm ivory, one gold accent.
// Maps: Natural Earth via world-atlas; cable routes are indicative and say so («المسارات تقريبية»).
import React, {useMemo} from 'react';
import {AbsoluteFill, random, useCurrentFrame} from 'remotion';
import {geoGraticule10, geoOrthographic, geoPath} from 'd3-geo';
import {feature} from 'topojson-client';
import world110 from 'world-atlas/land-110m.json';
import {BRAND} from '../brand';
import {BAND2, C, NUM2, SAFE, TITLE2} from '../theme';
import {easeIn, easeOut, fadeIn, fadeOut, keys, tw} from '../lib/anim';
import {Svg} from '../library/Stage';
import {RegionMap, useRegion} from '../library/Maps';
import {NamePlate} from '../library/NamePlate';
import {at, endOf, SceneProps} from './types';

const B = BRAND.color;
type LonLat = [number, number];
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const LAND = feature(world110 as any, (world110 as any).objects.land);

const GLOW = '#9FD3DA'; // light in the fibre: cool, so the brand's gold stays for words and numbers
const PULSE = B.lamp;

/** Calm arrival of a text block (type v2): fade, short rise, soft focus pull. */
const reveal = (f: number, t0: number, dur = 18): React.CSSProperties => {
  const k = tw(f, [t0, t0 + dur], [0, 1], easeOut);
  return {opacity: k, translate: `0 ${(1 - k) * 22}px`, filter: k < 1 ? `blur(${(1 - k) * 6}px)` : undefined};
};

const Top: React.FC<{y: number; children: React.ReactNode; style?: React.CSSProperties}> = ({y, children, style}) => (
  <div style={{position: 'absolute', top: y, left: SAFE.left, right: SAFE.right - 80, textAlign: 'center', ...style}}>{children}</div>
);

const Chip: React.FC<{f: number; t: number; size?: number; children: React.ReactNode}> = ({f, t, size = 30, children}) => (
  <div style={{...BAND2, display: 'inline-block', fontSize: size, padding: `${size * 0.2}px ${size * 0.6}px`, color: C.silver, ...reveal(f, t, 14)}}>{children}</div>
);

const Approx: React.FC<{f: number; x: number; y: number; t?: number}> = ({f, x, y, t = 10}) => (
  <div style={{position: 'absolute', left: x, top: y, ...BAND2, fontSize: 26, padding: '4px 14px', color: C.silverDim, opacity: fadeIn(f, t, 10)}}>
    المسارات تقريبية
  </div>
);

const Count: React.FC<{f: number; t: number; to: number; dec?: number; dur?: number}> = ({f, t, to, dec = 0, dur = 26}) => {
  const v = to * tw(f, [t, t + dur], [0, 1], easeOut);
  return <>{v.toFixed(dec)}</>;
};

// ------------------------------------------------------------------ the deep: one 2.5D world for s01 and s07
/** Underwater layers. `k` is the depth: 0 just under the surface, 1 on the seabed. */
export const Deep: React.FC<{f: number; k: number; cable?: number; flicker?: number; push?: number; children?: React.ReactNode}> = ({
  f, k, cable = 1, flicker = 0, push = 0, children,
}) => {
  const snow = useMemo(() => Array.from({length: 70}, (_, i) => ({
    x: random(`sx${i}`) * 1080, y: random(`sy${i}`) * 1920, r: 1.2 + random(`sr${i}`) * 3.2, z: 0.4 + random(`sz${i}`) * 1.2,
  })), []);
  const bedY = 1920 - k * 1000; // the seabed rises into view as we dive
  const on = cable * (1 - 0.85 * flicker);
  const pulseOff = -f * 9;
  // the cable lies on the sand from the near left to the far right
  const cy = (x: number) => bedY + 330 - x * 0.3 + Math.sin(x / 260) * 26;
  const cableD = `M -60 ${cy(-60)} C 260 ${cy(260) + 30}, 640 ${cy(640) - 10}, 1140 ${cy(1140)}`;
  return (
    <AbsoluteFill style={{background: '#02080B'}}>
      <AbsoluteFill style={{scale: String(1 + push * 0.08), transformOrigin: '50% 70%'}}>
        <Svg>
          <defs>
            <linearGradient id="deepWater" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor={k < 0.5 ? '#2E6C78' : '#123843'} stopOpacity={1 - k * 0.55} />
              <stop offset="0.45" stopColor="#0B2630" />
              <stop offset="1" stopColor="#02080B" />
            </linearGradient>
            <linearGradient id="sandBed" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#3A3226" />
              <stop offset="1" stopColor="#14110D" />
            </linearGradient>
            <filter id="cableGlow" x="-20%" y="-50%" width="140%" height="200%"><feGaussianBlur stdDeviation="9" /></filter>
            <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="3" /></filter>
          </defs>
          <rect width={1080} height={1920} fill="url(#deepWater)" />
          {/* light from the surface: rays that fade with depth */}
          {[0, 1, 2, 3, 4].map((i) => {
            const x = 140 + i * 210 + Math.sin(f / 40 + i) * 30;
            return <path key={i} d={`M ${x - 30} -40 L ${x + 40} -40 L ${x + 260} 1500 L ${x - 120} 1500 Z`} fill="#BFE6EA"
              opacity={(0.07 - i * 0.006) * (1 - k) ** 1.5} filter="url(#soft)" />;
          })}
          {/* far ridge */}
          <path d={`M -20 ${bedY + 80} C 200 ${bedY - 10}, 420 ${bedY + 60}, 640 ${bedY + 10} S 980 ${bedY + 40}, 1100 ${bedY - 20} L 1100 1960 L -20 1960 Z`}
            fill="#0E1E24" opacity={0.9} />
          {/* the sand */}
          <path d={`M -20 ${bedY + 230} C 300 ${bedY + 180}, 700 ${bedY + 250}, 1100 ${bedY + 160} L 1100 1960 L -20 1960 Z`} fill="url(#sandBed)" />
          {Array.from({length: 9}, (_, i) => (
            <path key={i} d={`M ${-40 + i * 40} ${bedY + 300 + i * 70} q 300 -40 600 -10 t 600 -30`} stroke="#4A4031" strokeWidth={2.5} fill="none" opacity={0.35} />
          ))}
          {/* the cable: glow, body, travelling pulses */}
          <path d={cableD} stroke={GLOW} strokeWidth={46} fill="none" opacity={0.45 * on} filter="url(#cableGlow)" />
          <path d={cableD} stroke="#15191B" strokeWidth={24} fill="none" strokeLinecap="round" />
          <path d={cableD} stroke={GLOW} strokeWidth={5} fill="none" opacity={0.9 * on} />
          <path d={cableD} stroke={PULSE} strokeWidth={9} fill="none" strokeDasharray="60 340" strokeDashoffset={pulseOff}
            opacity={on} strokeLinecap="round" filter="url(#soft)" />
          {/* marine snow: drifts slowly, rushes upward while the camera dives */}
          {snow.map((s, i) => {
            const y = ((s.y - k * 2600 * s.z - f * 0.6 * s.z) % 1920 + 1920) % 1920;
            return <circle key={i} cx={s.x + Math.sin(f / 30 + i) * 6} cy={y} r={s.r * s.z} fill="#CFE7E8" opacity={0.18 + 0.2 * s.z} />;
          })}
          {children}
        </Svg>
      </AbsoluteFill>
      <AbsoluteFill style={{background: 'radial-gradient(120% 70% at 50% 60%, rgba(0,0,0,0) 45%, rgba(0,0,0,0.65) 100%)'}} />
    </AbsoluteFill>
  );
};

/** A point on the seabed cable of <Deep k={1}> (x in px), for glyphs that ride the light. */
const cableAt = (x: number, k = 1) => {
  const bedY = 1920 - k * 1000;
  return bedY + 330 - x * 0.3 + Math.sin(x / 260) * 26 - 6;
};

// ------------------------------------------------------------------ s01 hook: a phone lights up, then the dive
export const CsHook: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const z0 = c1 - 8, z1 = c1 + 8; // push into the screen light
  const zoom = keys(f, [[0, 1], [z0, 1.04], [z1, 7]], easeIn);
  const phoneO = 1 - tw(f, [z1 - 4, z1 + 6], [0, 1]);
  const k = keys(f, [[z1 - 2, 0], [p.dur - 6, 1]], easeOut);
  const lit = tw(f, [0, 6], [0, 1], easeOut);
  const note = tw(f, [4, 14], [0, 1], easeOut);
  const qO = 1 - tw(f, [c1 + 2, c1 + 12], [0, 1]);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Deep f={f} k={k} cable={tw(f, [p.dur - 40, p.dur - 10], [0.2, 1])} />
      {phoneO > 0 && (
        <AbsoluteFill style={{opacity: phoneO, background: '#000'}}>
          <AbsoluteFill style={{scale: String(zoom), transformOrigin: '540px 900px'}}>
            {/* the room, lit only by the phone */}
            <AbsoluteFill style={{opacity: lit, background: 'radial-gradient(50% 32% at 50% 47%, rgba(120,190,200,0.22) 0%, rgba(0,0,0,0) 100%)'}} />
            <div style={{position: 'absolute', left: 540 - 170, top: 900 - 340, width: 340, height: 680, borderRadius: 54, background: '#0B0D0E',
              border: '3px solid #2A2E30', boxShadow: `0 0 ${80 * lit}px rgba(140,210,220,${0.35 * lit})`}}>
              <div style={{position: 'absolute', inset: 14, borderRadius: 46, overflow: 'hidden', opacity: lit,
                background: 'linear-gradient(180deg, #8CCBD2 0%, #3F8C98 45%, #12424C 100%)'}}>
                <div style={{position: 'absolute', top: 70, left: 26, right: 26, height: 110, borderRadius: 26, background: 'rgba(243,229,207,0.92)',
                  opacity: note, translate: `0 ${(1 - note) * -30}px`, display: 'flex', alignItems: 'center', gap: 16, padding: '0 22px', direction: 'rtl'}}>
                  <div style={{width: 58, height: 58, borderRadius: 16, background: '#2E6C78'}} />
                  <div style={{flex: 1}}>
                    <div style={{height: 14, width: '70%', borderRadius: 7, background: '#3B3A36', opacity: 0.8}} />
                    <div style={{height: 12, width: '92%', borderRadius: 6, background: '#3B3A36', opacity: 0.4, marginTop: 14}} />
                  </div>
                </div>
              </div>
            </div>
          </AbsoluteFill>
        </AbsoluteFill>
      )}
      {/* the hook as text: a question, from frame 0 */}
      <Top y={300} style={{opacity: qO}}>
        <div style={{...TITLE2, fontSize: 84, whiteSpace: 'nowrap', ...reveal(f, 0, 12)}}>
          من أين يأتي <span style={{color: C.gold}}>إنترنتُك</span>؟
        </div>
      </Top>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s02 the globe and the routes
const ROUTES: LonLat[][] = [
  [[-74, 40.5], [-40, 47], [-5.5, 50.1]], // New York - Cornwall
  [[-76, 36.8], [-35, 41], [-2.9, 43.3]], // Virginia - Bilbao
  [[-38.5, -3.7], [-25, 15], [-8.9, 37.9]], // Fortaleza - Sines
  [[18.4, -33.9], [5, -10], [-5, 20], [-9.1, 38.7]], // Cape Town - Lisbon
  [[5.4, 43.3], [18, 35], [29.9, 31.2], [32.5, 29.5], [39.2, 21.5], [43.4, 12.6], [56, 15], [72.8, 19]], // Marseille - Mumbai
  [[72.8, 19], [80, 6], [95, 6], [103.8, 1.3]], // Mumbai - Singapore
  [[103.8, 1.3], [110, 10], [114.2, 22.3], [121.5, 25.1], [139.8, 35.6]], // Singapore - Tokyo
  [[139.8, 35.6], [170, 45], [-160, 40], [-122.5, 37.7]], // Tokyo - California
  [[-118.4, 33.9], [-157.9, 21.3], [170, -10], [151.2, -33.9]], // Los Angeles - Sydney
  [[103.8, 1.3], [115, -15], [151.2, -33.9]], // Singapore - Sydney
  [[39.7, -4.1], [48, 5], [43.4, 12.6]], // Mombasa - Bab el-Mandeb
  [[-80.1, 26.7], [-66, 18.4], [-46, -2], [-43.2, -22.9]], // Florida - Rio
];

const Globe: React.FC<{f: number; cx: number; cy: number; r: number; lon: number; lat?: number; drawT: [number, number]; pulses?: boolean; wraps?: number}> = ({
  f, cx, cy, r, lon, lat = -12, drawT, pulses = true, wraps = 0,
}) => {
  const proj = useMemo(() => geoOrthographic().scale(r).translate([cx, cy]).rotate([-lon, lat]).clipAngle(90), [cx, cy, r, lon, lat]);
  const path = geoPath(proj);
  const draw = tw(f, drawT, [0, 1], easeOut);
  return (
    <g>
      <defs>
        <radialGradient id="ocean" cx="0.42" cy="0.38" r="0.7">
          <stop offset="0" stopColor="#1C3D49" />
          <stop offset="1" stopColor="#081419" />
        </radialGradient>
        <filter id="routeGlow" x="-10%" y="-10%" width="120%" height="120%"><feGaussianBlur stdDeviation="5" /></filter>
      </defs>
      <circle cx={cx} cy={cy} r={r + 26} fill="none" stroke={GLOW} strokeWidth={2} opacity={0.12} />
      <circle cx={cx} cy={cy} r={r} fill="url(#ocean)" />
      <path d={path(geoGraticule10()) ?? ''} fill="none" stroke="#9FD3DA" strokeWidth={1} opacity={0.07} />
      {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
      <path d={path(LAND as any) ?? ''} fill="#3A3A34" stroke="#5B5A50" strokeWidth={1.2} />
      {ROUTES.map((pts, i) => {
        const d = path({type: 'LineString', coordinates: pts}) ?? '';
        if (!d) return null;
        const k = tw(draw, [i * 0.04, 0.5 + i * 0.04], [0, 1]);
        return (
          <g key={i}>
            <path d={d} pathLength={1} stroke={GLOW} strokeWidth={9} fill="none" opacity={0.35} strokeDasharray={`${k} 2`} filter="url(#routeGlow)" />
            <path d={d} pathLength={1} stroke={GLOW} strokeWidth={3} fill="none" opacity={0.95} strokeDasharray={`${k} 2`} />
            {pulses && k >= 1 && (
              <path d={d} pathLength={1} stroke={PULSE} strokeWidth={6} fill="none" strokeLinecap="round"
                strokeDasharray="0.03 0.27" strokeDashoffset={-((f * 0.012 + i * 0.07) % 0.3)} />
            )}
          </g>
        );
      })}
      {/* s03: one thread winding round the globe, loop after loop */}
      {Array.from({length: Math.ceil(wraps)}, (_, i) => {
        const a = (i * 47) % 180, t = Math.min(1, wraps - i);
        return (
          <ellipse key={`w${i}`} cx={cx} cy={cy} rx={r + 6 + (i % 5) * 3} ry={(r + 6) * (0.18 + 0.16 * ((i * 7) % 5))} fill="none" stroke={PULSE}
            strokeWidth={2.4} opacity={0.75} pathLength={1} strokeDasharray={`${t} 2`} transform={`rotate(${a} ${cx} ${cy})`} />
        );
      })}
      <circle cx={cx} cy={cy} r={r} fill="none" stroke="#000" strokeOpacity={0.5} strokeWidth={60} filter="url(#routeGlow)" />
    </g>
  );
};

export const CsWorld: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1);
  const lon = keys(f, [[0, -38], [p.dur, 22]]);
  const r = keys(f, [[0, 300], [14, 440]], easeOut);
  return (
    <AbsoluteFill style={{background: '#030A0D'}}>
      <Svg>
        <Globe f={f} cx={540} cy={930} r={r} lon={lon} drawT={[4, 56]} />
      </Svg>
      <Top y={170}>
        <div style={{...NUM2, fontSize: 150, lineHeight: 1.05, color: C.glow, ...reveal(f, c0 + 2, 12)}}>
          <span style={{direction: 'ltr', unicodeBidi: 'isolate'}}>+<Count f={f} t={c0 + 2} to={99} />%</span>
        </div>
        <div style={{...BAND2, display: 'inline-block', fontSize: 44, padding: '6px 26px', marginTop: 6, ...reveal(f, c0 + 10, 16)}}>من البيانات بين القارّات</div>
      </Top>
      <div style={{position: 'absolute', top: 1180, left: 0, right: 0, textAlign: 'center'}}>
        <Chip f={f} t={c1 + 30}>تقدير · حسب الاتحاد الدولي للاتصالات</Chip>
      </div>
      <Approx f={f} x={SAFE.left} y={1110} t={30} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s03 length round the Earth, then the hose
const CableSection: React.FC<{x: number; y: number; r: number; f: number}> = ({x, y, r, f}) => (
  <g transform={`translate(${x},${y})`}>
    <circle r={r} fill="#16191B" stroke="#2C3134" strokeWidth={3} />
    <circle r={r * 0.78} fill="#2A2C2B" />
    {Array.from({length: 22}, (_, i) => {
      const a = (i / 22) * Math.PI * 2;
      return <circle key={i} cx={Math.cos(a) * r * 0.66} cy={Math.sin(a) * r * 0.66} r={r * 0.095} fill="#8E979D" stroke="#5E666B" strokeWidth={1.5} />;
    })}
    <circle r={r * 0.5} fill="#B07A45" />
    <circle r={r * 0.42} fill="#1F2324" />
    <circle r={r * 0.3} fill="#0D1A1D" />
    {Array.from({length: 8}, (_, i) => {
      const a = (i / 8) * Math.PI * 2 + f / 60;
      return <circle key={i} cx={Math.cos(a) * r * 0.16} cy={Math.sin(a) * r * 0.16} r={r * 0.035} fill={GLOW} opacity={0.6 + 0.4 * Math.sin(f / 5 + i)} />;
    })}
  </g>
);

const HoseSection: React.FC<{x: number; y: number; r: number}> = ({x, y, r}) => (
  <g transform={`translate(${x},${y})`}>
    <circle r={r} fill="#3F6B4A" stroke="#2C4C35" strokeWidth={4} />
    <circle r={r * 0.92} fill="none" stroke="#5E8A66" strokeWidth={3} opacity={0.6} />
    <circle r={r * 0.68} fill="#0C0F0E" />
  </g>
);

export const CsLength: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1);
  const wraps = 37 * tw(f, [c0 + 2, c1 - 8], [0, 1]);
  const out = tw(f, [c1 - 10, c1 + 2], [0, 1], easeIn);
  const sec = tw(f, [c1 - 2, c1 + 14], [0, 1], easeOut);
  return (
    <AbsoluteFill style={{background: '#030A0D'}}>
      <AbsoluteFill style={{opacity: 1 - out, scale: String(1 - 0.35 * out)}}>
        <Svg>
          <Globe f={f} cx={540} cy={930} r={380} lon={keys(f, [[0, 22], [p.dur, 60]])} drawT={[-60, -1]} pulses={false} wraps={wraps} />
        </Svg>
        <Top y={170}>
          <div style={{...NUM2, fontSize: 128, lineHeight: 1.1, color: C.glow, direction: 'rtl', ...reveal(f, c0, 12)}}>
            <span style={{direction: 'ltr', unicodeBidi: 'isolate'}}>+<Count f={f} t={c0} to={1.5} dec={1} dur={34} /></span> مليون كم
          </div>
          <div style={{...BAND2, display: 'inline-block', fontSize: 40, padding: '6px 24px', marginTop: 4, ...reveal(f, c0 + 10, 16)}}>كابلات في الخدمة · مطلع 2026</div>
        </Top>
      </AbsoluteFill>
      {sec > 0 && (
        <AbsoluteFill style={{opacity: sec}}>
          <Svg>
            <CableSection x={720} y={900} r={230 * (0.85 + 0.15 * sec)} f={f} />
            <HoseSection x={300} y={900} r={210 * (0.85 + 0.15 * sec)} />
          </Svg>
          <div style={{position: 'absolute', top: 1170, left: 720, translate: '-50% 0', ...BAND2, fontSize: 40, padding: '4px 20px', ...reveal(f, c1 + 8)}}>الكابل</div>
          <div style={{position: 'absolute', top: 1170, left: 300, translate: '-50% 0', ...BAND2, fontSize: 40, padding: '4px 20px', ...reveal(f, c1 + 14)}}>خرطوم حديقة</div>
          <Top y={250}>
            <div style={{...NUM2, fontSize: 120, color: C.glow, ...reveal(f, c1 + 4, 14)}}>نحو <span style={{direction: 'ltr', unicodeBidi: 'isolate'}}>17–20</span> مم</div>
            <div style={{marginTop: 10}}><Chip f={f} t={c1 + 30}>في أعماق المحيط · حسب لجنة حماية الكابلات</Chip></div>
          </Top>
        </AbsoluteFill>
      )}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s04 / s06 the Matsu map
const MATSU: LonLat[] = [[119.94, 26.16], [119.99, 26.23], [120.49, 26.37], [119.95, 25.97], [120.27, 26.21]]; // Nangan, Beigan, Dongyin, Juguang, (islet)
const TW_A: LonLat = [121.42, 25.17], TW_B: LonLat = [121.05, 25.06]; // indicative landings on Taiwan's north-west coast
const ROUTE1: LonLat[] = [TW_A, [120.9, 25.75], [119.97, 26.14]];
const ROUTE2: LonLat[] = [TW_B, [120.5, 25.5], [119.95, 26.0]];
const BREAK1 = 0.42, BREAK2 = 0.55; // where along each line the ship crosses (indicative)

const MatsuMap: React.FC<{f: number; z: number; cut1: number; cut2: number; fix1?: number; night?: number; lightsOff: number;
  boat?: number; cargo?: number; repair?: number; children?: React.ReactNode}> = ({f, z, cut1, cut2, fix1 = 0, night = 0, lightsOff, boat = -1, cargo = -1,
  repair = -1, children}) => {
  const proj = useRegion([[118.9, 23.6], [122.1, 26.6]], [[30, 260], [1050, 1300]]);
  const pt = (ll: LonLat) => proj(ll) as [number, number];
  const line = (pts: LonLat[]) => {
    const P = pts.map(pt);
    return `M ${P[0][0]} ${P[0][1]} Q ${P[1][0]} ${P[1][1]} ${P[2][0]} ${P[2][1]}`;
  };
  const along = (pts: LonLat[], t: number) => {
    const [a, b, c] = pts.map(pt);
    const u = 1 - t;
    return [u * u * a[0] + 2 * u * t * b[0] + t * t * c[0], u * u * a[1] + 2 * u * t * b[1] + t * t * c[1]];
  };
  const Cable: React.FC<{pts: LonLat[]; cut: number; brk: number; fix?: number}> = ({pts, cut, brk, fix = 0}) => {
    const d = line(pts);
    const alive = Math.max(1 - cut, fix);
    const gap = 0.05 * cut * (1 - fix);
    return (
      <g>
        <path d={d} pathLength={1} stroke={GLOW} strokeWidth={16} fill="none" opacity={0.3 * alive} filter="url(#mGlow)" />
        <path d={d} pathLength={1} stroke={alive > 0.5 ? GLOW : '#5B6468'} strokeWidth={5} fill="none"
          strokeDasharray={gap > 0 ? `${brk - gap} ${2 * gap} 2` : undefined} opacity={0.4 + 0.6 * alive} />
        {alive > 0.5 && <path d={d} pathLength={1} stroke={PULSE} strokeWidth={7} fill="none" strokeLinecap="round"
          strokeDasharray="0.02 0.18" strokeDashoffset={-((f * 0.01) % 0.2)} opacity={alive} />}
        {cut > 0 && cut < 1 && (() => {
          const [x, y] = along(pts, brk);
          return <circle cx={x} cy={y} r={20 + 60 * cut} fill="none" stroke={C.rust} strokeWidth={6 * (1 - cut)} opacity={1 - cut} />;
        })()}
      </g>
    );
  };
  const ship = (pts: LonLat[], brk: number, t: number, kind: 'boat' | 'cargo' | 'repair') => {
    if (t < 0 || t > 1) return null;
    const [x, y] = along(pts, brk);
    const dx = (t - 0.5) * (kind === 'repair' ? 0 : 520), dy = (t - 0.5) * (kind === 'repair' ? 0 : -260);
    const rx = kind === 'repair' ? x + (1 - Math.min(1, t * 1.6)) * 420 : x + dx;
    const ry = kind === 'repair' ? y - (1 - Math.min(1, t * 1.6)) * 520 : y + dy;
    const L = kind === 'boat' ? 34 : kind === 'cargo' ? 70 : 58;
    const ang = kind === 'repair' ? 140 : -27;
    return (
      <g transform={`translate(${rx},${ry}) rotate(${ang})`} opacity={tw(t, [0, 0.08], [0, 1]) * (kind === 'repair' ? 1 : tw(t, [0.92, 1], [1, 0]))}>
        <path d={`M ${-L * 2.2} 0 L ${-L * 0.9} 0`} stroke="#E8DDCB" strokeWidth={3} opacity={0.35} />
        <path d={`M ${-L / 2} ${-L * 0.18} L ${L * 0.32} ${-L * 0.18} L ${L / 2} 0 L ${L * 0.32} ${L * 0.18} L ${-L / 2} ${L * 0.18} Z`}
          fill={kind === 'boat' ? '#C9A97E' : kind === 'cargo' ? '#8E5A3C' : '#E8DDCB'} stroke={C.ink} strokeWidth={3} />
        {kind === 'repair' && <circle cx={L * 0.5} cy={0} r={7} fill={C.glow} />}
      </g>
    );
  };
  const lights = 1 - lightsOff;
  return (
    <AbsoluteFill style={{scale: String(z), transformOrigin: '520px 640px'}}>
      <Svg>
        <defs><filter id="mGlow" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6" /></filter></defs>
        <RegionMap proj={proj} land="#3D3B33" water="#0C1D24" states={false} />
        <Cable pts={ROUTE1} cut={cut1} brk={BREAK1} fix={fix1} />
        <Cable pts={ROUTE2} cut={cut2} brk={BREAK2} />
        {ship(ROUTE1, BREAK1, boat, 'boat')}
        {ship(ROUTE2, BREAK2, cargo, 'cargo')}
        {ship(ROUTE1, BREAK1, repair, 'repair')}
        {MATSU.map((ll, i) => {
          const [x, y] = pt(ll);
          return (
            <g key={i}>
              <circle cx={x} cy={y} r={i === 0 ? 13 : 9} fill="#5A5648" stroke={C.ink} strokeWidth={2} />
              <circle cx={x} cy={y} r={i === 0 ? 30 : 20} fill={C.glow} opacity={0.35 * lights} filter="url(#mGlow)" />
              <circle cx={x} cy={y} r={4} fill={C.glow} opacity={lights} />
            </g>
          );
        })}
      </Svg>
      <AbsoluteFill style={{background: '#000', opacity: 0.35 * night, pointerEvents: 'none'}} />
      {children}
    </AbsoluteFill>
  );
};

const DateCard: React.FC<{f: number; t: number; day: string; year: string; out?: number}> = ({f, t, day, year, out}) => (
  <div style={{position: 'absolute', top: 150, left: 0, right: 0, textAlign: 'center', opacity: fadeIn(f, t, 6) * (out ? fadeOut(f, out, 6) : 1),
    scale: String(tw(f, [t, t + 8], [1.15, 1]))}}>
    <span style={{...BAND2, display: 'inline-block', padding: '6px 28px', direction: 'rtl'}}>
      <span style={{...NUM2, fontSize: 70, color: C.glow, textShadow: 'none', WebkitTextStroke: '0px'}}>{day}</span>
      <span style={{...NUM2, fontSize: 70, marginRight: 18, textShadow: 'none', WebkitTextStroke: '0px'}}>{year}</span>
    </span>
  </div>
);

const MapLabels: React.FC<{f: number; first?: boolean}> = ({f, first}) => (
  <>
    <div style={{position: 'absolute', left: 50, top: 700, ...BAND2, fontSize: 40, padding: '4px 18px', opacity: fadeIn(f, 4, 10)}}>الصين</div>
    <div style={{position: 'absolute', left: 770, top: 960, ...BAND2, fontSize: 44, padding: '4px 18px', opacity: fadeIn(f, 6, 10)}}>تايوان</div>
    {first ? (
      <NamePlate x={70} y={450} anchor="left" ar="جزر ماتسو" en="Matsu Islands" size={44} o={fadeIn(f, 8, 10)} />
    ) : (
      <div style={{position: 'absolute', left: 80, top: 460, ...BAND2, fontSize: 40, padding: '4px 18px', opacity: fadeIn(f, 4, 10)}}>جزر ماتسو</div>
    )}
  </>
);

export const CsMatsu: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c3 = at(p, 3);
  const hit1 = c1 + 39, hit2 = c3 + 36; // the impacts in the mix: off 1.3 s and 1.2 s
  const boat = tw(f, [hit1 - 30, hit1 + 30], [0, 1]) * (f >= hit1 - 30 && f <= hit1 + 30 ? 1 : f > hit1 + 30 ? 2 : -1);
  const cargo = tw(f, [hit2 - 30, hit2 + 30], [0, 1]) * (f >= hit2 - 30 && f <= hit2 + 30 ? 1 : f > hit2 + 30 ? 2 : -1);
  return (
    <AbsoluteFill style={{background: '#0C1D24'}}>
      <MatsuMap f={f} z={keys(f, [[0, 1.0], [p.dur, 1.06]])} cut1={tw(f, [hit1, hit1 + 14], [0, 1])} cut2={tw(f, [hit2, hit2 + 14], [0, 1])}
        lightsOff={tw(f, [hit2 + 10, hit2 + 40], [0, 0.8])} boat={boat} cargo={cargo}>
        <MapLabels f={f} first />
      </MatsuMap>
      <DateCard f={f} t={c1} day="2 فبراير" year="2023" out={c3} />
      <DateCard f={f} t={c3} day="8 فبراير" year="2023" />
      <Approx f={f} x={SAFE.left} y={1180} t={20} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s05 the wait: a phone, then the night street
export const CsWait: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const pull = tw(f, [c1 - 10, c1 + 16], [0, 1], easeOut);
  const prog = 0.08 + 0.1 * tw(f, [0, c1], [0, 1]);
  const crowd = useMemo(() => Array.from({length: 26}, (_, i) => {
    const y = 1080 + random(`cy${i}`) * 170;
    return {x: 90 + random(`cx${i}`) * 900, y, s: 0.55 + (y - 1080) / 170 * 0.5, side: random(`cd${i}`) > 0.5 ? 1 : -1};
  }).sort((a, b) => a.y - b.y), []);
  return (
    <AbsoluteFill style={{background: '#04070B'}}>
      {/* the street at night (revealed by the pull back) */}
      <AbsoluteFill style={{opacity: pull}}>
        <Svg>
          <defs>
            <linearGradient id="nightSky" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0" stopColor="#0A1424" />
              <stop offset="1" stopColor="#15202C" />
            </linearGradient>
            <radialGradient id="door" cx="0.5" cy="0.6" r="0.6">
              <stop offset="0" stopColor="#F3E5CF" stopOpacity={0.9} />
              <stop offset="1" stopColor="#E3A56A" stopOpacity={0} />
            </radialGradient>
            <filter id="pg" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="8" /></filter>
          </defs>
          <rect width={1080} height={1920} fill="url(#nightSky)" />
          <path d="M 0 720 L 160 720 L 160 640 L 330 640 L 330 700 L 760 700 L 760 600 L 940 600 L 940 680 L 1080 680 L 1080 1300 L 0 1300 Z" fill="#0D1117" />
          <rect x={430} y={760} width={220} height={300} fill="#E8C089" opacity={0.85} />
          <rect x={300} y={700} width={480} height={520} fill="url(#door)" opacity={0.55} />
          <rect x={0} y={1260} width={1080} height={660} fill="#07090C" />
          {/* the Wi-Fi sign over the door */}
          <g transform="translate(540,720)" stroke={C.glow} strokeWidth={7} fill="none" strokeLinecap="round" opacity={0.6 + 0.4 * Math.sin(f / 9)}>
            {[18, 36, 54].map((r) => <path key={r} d={`M ${-r * 0.8} ${-r * 0.55} A ${r} ${r} 0 0 1 ${r * 0.8} ${-r * 0.55}`} />)}
            <circle r={6} fill={C.glow} stroke="none" />
          </g>
          {/* people waiting: dark shapes against the doorway light, each lit by a phone */}
          {crowd.map((c, i) => {
            const rim = c.x < 540 ? 1 : -1; // the doorway light catches the edge facing it
            return (
              <g key={i} transform={`translate(${c.x},${c.y}) scale(${c.s})`}>
                <path d="M -50 200 C -52 60 -46 10 -30 0 C -14 -8 14 -8 30 0 C 46 10 52 60 50 200 Z" fill="#0C0F13" />
                <rect x={-9} y={-30} width={18} height={26} fill="#0C0F13" />
                <ellipse cx={0} cy={-56} rx={21} ry={27} fill="#0C0F13" />
                <path d={`M ${rim * 21} -60 A 21 27 0 0 ${rim > 0 ? 0 : 1} ${rim * 8} -82 M ${rim * 30} 2 C ${rim * 44} 12 ${rim * 50} 60 ${rim * 50} 120`}
                  stroke="#E3A56A" strokeWidth={3} fill="none" opacity={0.35} />
                <circle cx={c.side * 12} cy={-22} r={30} fill="#9FD3DA" opacity={0.16} filter="url(#pg)" />
                <rect x={c.side * 12 - 8} y={-14} width={16} height={26} rx={3} fill="#CDEBF0" opacity={0.8 + 0.2 * Math.sin(f / 7 + i)} />
              </g>
            );
          })}
        </Svg>
      </AbsoluteFill>
      {/* the phone close-up */}
      <AbsoluteFill style={{opacity: 1 - pull, scale: String(1 - 0.75 * pull), transformOrigin: '540px 1080px'}}>
        <div style={{position: 'absolute', left: 170, top: 240, width: 740, height: 990, borderRadius: 84, background: '#0E1113',
          border: '4px solid #2A2E30', overflow: 'hidden'}}>
          <div style={{position: 'absolute', inset: 22, borderRadius: 72, background: 'linear-gradient(180deg, #16232A 0%, #0B1216 100%)'}}>
            <div style={{position: 'absolute', top: 250, right: 46, maxWidth: 520, padding: '30px 38px', borderRadius: 40, background: '#2E6C78',
              display: 'flex', gap: 14, direction: 'rtl'}}>
              {[0, 1, 2].map((i) => <div key={i} style={{width: 22, height: 22, borderRadius: 11, background: C.ivory, opacity: 0.35 + 0.65 * ((Math.floor(f / 8) % 3) === i ? 1 : 0)}} />)}
            </div>
            <div style={{position: 'absolute', top: 390, right: 52, ...BAND2, background: 'none', fontSize: 40, color: C.silver, direction: 'rtl'}}>جارٍ الإرسال…</div>
            <div style={{position: 'absolute', top: 470, right: 52, left: 52, height: 10, borderRadius: 5, background: '#26343A'}}>
              <div style={{position: 'absolute', right: 0, top: 0, bottom: 0, width: `${prog * 100}%`, borderRadius: 5, background: C.glow}} />
            </div>
            <svg style={{position: 'absolute', top: 570, left: 288}} width={120} height={120} viewBox="-60 -60 120 120">
              <circle r={50} fill="none" stroke={C.silverDim} strokeWidth={6} />
              <line x1={0} y1={0} x2={0} y2={-38} stroke={C.glow} strokeWidth={6} strokeLinecap="round" transform={`rotate(${f * 6})`} />
              <line x1={0} y1={0} x2={24} y2={0} stroke={C.silver} strokeWidth={6} strokeLinecap="round" transform={`rotate(${f * 0.5})`} />
            </svg>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s06 the repair ship
export const CsRepair: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1);
  // v2 (2026-12-21) reads «حتّى أعادت سفينة إصلاح أحد الكابلين» as one phrase: the line relights on «أحد الكابلين»
  const c2 = p.cues.length >= 3 ? at(p, 2) : c1 + Math.round((endOf(p, 1) - c1) * 0.55);
  const fix = tw(f, [c2 + 8, c2 + 30], [0, 1], easeOut);
  return (
    <AbsoluteFill style={{background: '#0C1D24'}}>
      <MatsuMap f={f} z={keys(f, [[0, 1.06], [p.dur, 1.1]])} cut1={1} cut2={1} fix1={fix} night={1 - fix}
        lightsOff={0.8 * (1 - fix)} repair={tw(f, [c1 - 6, c2 + 6], [0, 1], easeOut) || (f > c2 ? 1 : -1)}>
        <MapLabels f={f + 20} />
      </MatsuMap>
      <Top y={170}>
        <div style={{...NUM2, fontSize: 120, color: C.glow, ...reveal(f, c0, 12), opacity: Math.min(fadeIn(f, c0, 12), fadeOut(f, c2, 8))}}>
          نحو <span style={{direction: 'ltr', unicodeBidi: 'isolate'}}><Count f={f} t={c0} to={50} dur={c1 - c0} /></span> يومًا
        </div>
      </Top>
      {f >= c2 - 2 && <DateCard f={f} t={c2} day="31 مارس" year="2023" />}
      <Approx f={f} x={SAFE.left} y={1180} t={10} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s07 what rides the cable, and the anchor
const Glyph: React.FC<{kind: 'msg' | 'coin' | 'call'; x: number; y: number; o: number}> = ({kind, x, y, o}) => (
  <g transform={`translate(${x},${y - 70})`} opacity={o} stroke={C.ivory} strokeWidth={5} fill="none" strokeLinecap="round" strokeLinejoin="round">
    <circle r={52} fill="rgba(14,30,36,0.75)" stroke={PULSE} strokeWidth={3} />
    {kind === 'msg' && <path d="M -26 -18 h 52 v 32 h -30 l -14 12 v -12 h -8 z" />}
    {kind === 'coin' && <g><circle r={24} /><path d="M 0 -14 v 28 M -8 -8 h 14 a 5 5 0 0 1 0 10 h -12 a 5 5 0 0 0 0 10 h 14" strokeWidth={4} /></g>}
    {kind === 'call' && <g><rect x={-28} y={-16} width={36} height={32} rx={6} /><path d="M 8 -6 l 20 -10 v 32 l -20 -10 z" /></g>}
  </g>
);

export const CsAnchor: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c3 = at(p, 3), c4 = at(p, 4);
  const land = c4 + 27; // the impact in the mix (off 0.9 s)
  const ay = keys(f, [[c4 - 4, -260], [land, cableAt(640) - 40]], easeIn);
  const puff = tw(f, [land, land + 24], [0, 1], easeOut);
  const flick = f >= land && f < land + 16 ? (Math.floor(f / 2) % 2 ? 1 : 0.4) : f >= land + 16 ? 0.35 : 0;
  const glyphs: ('msg' | 'coin' | 'call')[] = ['msg', 'coin', 'call'];
  return (
    <AbsoluteFill>
      <Deep f={f} k={1} flicker={flick} push={tw(f, [0, p.dur], [0, 1])}>
        {glyphs.map((g, i) => {
          const t0 = at(p, i);
          const x = keys(f, [[t0, -80], [t0 + 120, 1160]]);
          return <Glyph key={g} kind={g} x={x} y={cableAt(x)} o={fadeIn(f, t0, 6) * fadeOut(f, t0 + 120, 10)} />;
        })}
        {f >= c4 - 4 && (
          <g transform={`translate(640,${ay})`}>
            <path d={`M 0 ${-2000} L 0 -150`} stroke="#6B7378" strokeWidth={10} strokeDasharray="22 10" />
            <g stroke="#5E676C" strokeWidth={22} fill="none" strokeLinecap="round">
              <path d="M 0 -130 L 0 60 M -70 10 C -60 70 60 70 70 10 M -88 0 L -70 10 L -60 -8 M 88 0 L 70 10 L 60 -8 M -36 -100 h 72" />
              <circle cx={0} cy={-150} r={17} strokeWidth={10} />
            </g>
            <path d="M -6 -128 L -6 50 M -64 12 C -54 58 54 58 64 12" stroke="#9FB0B6" strokeWidth={4} fill="none" opacity={0.6} />
          </g>
        )}
        {puff > 0 && Array.from({length: 14}, (_, i) => (
          <circle key={i} cx={640 + (random(`p${i}`) - 0.5) * 380 * puff} cy={cableAt(640) + 20 - random(`q${i}`) * 140 * puff}
            r={18 + 30 * puff} fill="#5A4E3B" opacity={0.45 * (1 - puff)} />
        ))}
      </Deep>
      <Top y={190}>
        <div style={{...NUM2, fontSize: 92, color: C.glow, direction: 'rtl', whiteSpace: 'nowrap', ...reveal(f, c3, 12)}}>
          <span style={{direction: 'ltr', unicodeBidi: 'isolate'}}>150–200</span> عطل كل عام
        </div>
        <div style={{...BAND2, display: 'inline-block', fontSize: 42, padding: '6px 24px', marginTop: 6, ...reveal(f, c3 + 8, 14)}}>
          أغلبها من الصيد ومراسي السفن
        </div>
        <div style={{marginTop: 12}}><Chip f={f} t={c4 + 30} size={28}>حسب الاتحاد الدولي للاتصالات ولجنة حماية الكابلات</Chip></div>
      </Top>
    </AbsoluteFill>
  );
};

