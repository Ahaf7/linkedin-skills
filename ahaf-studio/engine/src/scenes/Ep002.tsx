// EP.002 Dammam No. 7 (founder's fixed prompt, 2026-12-16): scenes of 3-6 s, motion in every scene, on-screen text
// for titles and key numbers only (the narration carries the story, the screen carries the numbers).
// Text rule: every word sits on its own plate or clear space, inside the safe area, above the captions band.
import React from 'react';
import {AbsoluteFill, random, useCurrentFrame} from 'remotion';
import {C, FONT, SAFE} from '../theme';
import {draw, easeOut, fadeIn, fadeOut, keys, pop, tw} from '../lib/anim';
import {Svg} from '../library/Stage';
import {Spotlight} from '../library/Harbor';
import {useRegion, RegionMap} from '../library/Maps';
import {BayWindow, CastShadow, Derrick1938, DesertGround, DesertSky, domeY, DraftingHand, GeologistFigure, GuideFigure, GuideHand, KHAMIS,
  layerPath, Layer, OIL, PLANE_TABLE, PlaneTable, Skyline, SleeveHand, STEINEKE, Strata, Tanker1930s, ValveWheel} from '../library/Oil';
import {NamePlate} from '../library/NamePlate';
import {at, cam, endOf, SceneProps} from './types';

type LonLat = [number, number];
const TOP = SAFE.top + 20;
// No dark plates or shadows behind words (founder, 2026-12-16): text sits on the picture and takes the ink of its
// backdrop: INK (umber) and INK_HI (deep bronze, for key numbers) on bright sky, sand and map land; C.paper and
// C.glow on dark ground, sea and night.
const INK = C.umber, INK_HI = '#7A3A10';
const hex = (h: string) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16));
const mix = (a: string, b: string, t: number) => {
  const A = hex(a), B2 = hex(b);
  return `rgb(${A.map((v, i) => Math.round(v + (B2[i] - v) * Math.min(1, Math.max(0, t)))).join(',')})`;
};

const Plate: React.FC<{x: number; y: number; o?: number; size?: number; color?: string; latin?: boolean; anchor?: 'center' | 'right' | 'left';
  bg?: string; children: React.ReactNode}> = ({x, y, o = 1, size = 44, color = C.paper, latin, anchor = 'center', bg, children}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: o,
    translate: anchor === 'center' ? '-50% 0' : anchor === 'right' ? '-100% 0' : '0 0',
    background: bg, padding: `${size * 0.18}px ${size * 0.45}px ${size * 0.26}px`, borderRadius: 14, whiteSpace: 'nowrap',
    fontFamily: latin ? FONT.latin : FONT.display, fontWeight: 800, fontSize: size, color,
    direction: latin ? 'ltr' : 'rtl', lineHeight: 1.25}}>{children}</div>
);

const Vignette: React.FC<{o?: number}> = ({o = 0.55}) => (
  <AbsoluteFill style={{background: `radial-gradient(110% 75% at 50% 45%, rgba(0,0,0,0) 55%, rgba(5,4,3,${o}) 100%)`}} />
);

// the section line under the Gulf: Bahrain dome (x 230) and Dammam dome (x 850); 0.2 px per metre at the crest
const SURF = 520;
const LAYERS = (arab: number): Layer[] => [
  {top: SURF, bot: 600, fill: '#BE9466', dots: 'rgba(90,60,35,0.35)'},
  {top: 600, bot: 684, fill: '#A98058', dots: 'rgba(70,48,30,0.3)'},
  {top: 684, bot: 730, fill: '#CDB892', dots: 'rgba(110,90,60,0.35)', name: 'bahrain'},
  {top: 730, bot: 852, fill: '#7F786E'},
  {top: 852, bot: 900, fill: arab > 0 ? '#8C6A3E' : '#6D6253', dots: 'rgba(40,30,20,0.35)', name: 'arab'},
  {top: 900, bot: 1500, fill: '#4B443D'},
];
const surfY = (x: number) => SURF + domeY(x) * 0.3;
const BAH_TOP = (x: number) => 684 + domeY(x);
const ARAB_TOP = (x: number) => 852 + domeY(x);

/** The cross-section world (sky, sea, land, layers). arab: Arab Zone glow 0..1. bahrainOil: Bahrain's full layer. */
const Section: React.FC<{f: number; id: string; arab?: number}> = ({f, id, arab = 0}) => (
  <g>
    <DesertSky id={id} horizon={SURF} mood="dusk" sun={[640, SURF - 60]} />
    <Strata layers={LAYERS(arab)} id={id} />
    {/* Bahrain's layer, full of oil under its dome crest */}
    <defs>
      <clipPath id={`bc${id}`}><rect x={40} y={0} width={400} height={2000} /></clipPath>
      <linearGradient id={`oil${id}`} x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor={OIL.amberLit} /><stop offset="1" stopColor="#3A2412" />
      </linearGradient>
    </defs>
    <path d={layerPath(684, 730)} fill={`url(#oil${id})`} clipPath={`url(#bc${id})`} opacity={0.92} />
    {/* the Arab Zone, deeper: glows under Dammam when the drill reaches it */}
    {arab > 0 && <path d={layerPath(852, 900)} fill={OIL.amberLit} opacity={0.65 * arab} clipPath={`url(#dc${id})`} />}
    <defs><clipPath id={`dc${id}`}><rect x={620} y={0} width={480} height={2000} /></clipPath></defs>
    {/* surface: Bahrain island, the sea, the Dammam coast */}
    <path d={`M -400 ${SURF - 40} L ${Array.from({length: 41}).map((_, i) => `${-400 + i * 47} ${surfY(-400 + i * 47).toFixed(1)}`).join(' L ')} L 1480 ${SURF - 40} Z`}
      fill="#C99B6A" />
    <path d={`M 430 ${SURF - 12} L 690 ${SURF - 12} L 690 ${SURF + 6} L 430 ${SURF + 6} Z`} fill="#1F4656" />
    {Array.from({length: 5}).map((_, i) => (
      <path key={i} d={`M ${440 + ((f * 0.6 + i * 52) % 240)} ${SURF - 6} q 10 -4 20 0`} stroke="rgba(255,255,255,0.35)" strokeWidth={2} fill="none" />
    ))}
    <rect x={-400} y={SURF + 4} width={1880} height={3} fill="rgba(20,14,10,0.4)" />
  </g>
);

// ------------------------------------------------------------------ s01 hook: six disappointing wells, then a seventh
const SIX: [number, number, number][] = [[95, 1062, 150], [205, 1050, 160], [318, 1066, 176], [430, 1048, 160], [532, 1070, 182], [640, 1054, 166]];

export const D7Hook: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const crosses = SIX.map((_, i) => 3 + i * 5);
  const n = crosses.filter((t) => f >= t).length;
  const lit = tw(f, [c1 - 2, c1 + 14], [0, 1], easeOut);
  const z = keys(f, [[0, 1.0], [c1, 1.06], [p.dur, 1.2]]);
  const fx = keys(f, [[0, 540], [c1, 560], [p.dur, 700]]), fy = keys(f, [[0, 980], [p.dur, 900]]);
  return (
    <AbsoluteFill style={{background: '#1C1512'}}>
      <Svg>
        <g transform={cam(z, fx, fy)}>
          <DesertSky id="h" horizon={1040} mood="dusk" sun={[860, 990]} />
          <DesertGround id="h" horizon={1040} f={f} />
          {SIX.map(([x, y, h], i) => (
            <g key={i} transform={`translate(${x},${y})`} opacity={1 - 0.35 * tw(f, [c1, c1 + 12], [0, 1])}>
              <Derrick1938 h={h} f={f} lit={0.3} id={`s${i}`} shed={i % 2 === 0} />
              {f >= crosses[i] && (
                <g transform={`translate(0,${-h * 0.55}) scale(${pop(f, crosses[i], 8)})`}>
                  <path d="M -26 -26 L 26 26 M 26 -26 L -26 26" stroke={C.red} strokeWidth={11} strokeLinecap="round" />
                </g>
              )}
            </g>
          ))}
          <g transform="translate(850,1250)">
            <Derrick1938 h={720} f={f} lit={0.25 + 0.75 * lit} gas={lit * 0.9} id="seven" />
          </g>
          <Spotlight cx={850} cy={760} rx={300} ry={460} id="h7" opacity={0.28 * lit} color="#FBD38C" />
        </g>
      </Svg>
      <Vignette o={0.5} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.6) 0%, rgba(5,6,8,0) 22%)'}} />
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', direction: 'ltr', opacity: 1 - tw(f, [c1 - 4, c1 + 2], [0, 1])}}>
        <span style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 150, color: INK}}>{Math.max(1, n)}</span>
        <span style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 110, color: C.red, marginLeft: 26}}>✗</span>
      </div>
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', opacity: fadeIn(f, c1, 6),
        scale: String(tw(f, [c1, c1 + 10], [1.25, 1], easeOut))}}>
        <span style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 170, color: INK_HI}}>7</span>
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s02 map: Dammam, six wells, no oil that pays
const DAMMAM: LonLat = [50.13, 26.32];
// results of wells 1-6 (AramcoWorld 1988, S2): x dry, w water with a little oil
const RESULTS: ('x' | 'w')[] = ['x', 'w', 'w', 'x', 'x', 'w'];

export const D7Map: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const proj = useRegion([[34, 12], [60, 32]], [[40, 220], [1040, 1220]]);
  const d = proj(DAMMAM) as [number, number];
  const z = keys(f, [[0, 1.0], [6, 1.0], [c1 - 4, 3.6]], easeOut);
  const fx = keys(f, [[6, 540], [c1 - 4, d[0] - 40]], easeOut), fy = keys(f, [[6, 720], [c1 - 4, d[1] + 120]], easeOut);
  const s = [(d[0] - fx) * z + 540, (d[1] - fy) * z + 960];
  const pin = pop(f, 10, 10);
  return (
    <AbsoluteFill style={{background: OIL.sea}}>
      <Svg>
        <g transform={cam(z, fx, fy)}>
          <RegionMap proj={proj} land="#C9A77A" water={OIL.sea} states={false} />
        </g>
        <g transform={`translate(${s[0]},${s[1]}) scale(${pin})`}>
          <circle r={34} fill="none" stroke={C.glow} strokeWidth={5} opacity={0.6 + 0.4 * Math.sin(f / 6)} />
          <circle r={13} fill={C.glow} stroke={C.ink} strokeWidth={4} />
        </g>
      </Svg>
      <Vignette o={0.45} />
      <Plate x={s[0] - 50} y={s[1] - 34} anchor="right" o={fadeIn(f, 12, 8)} size={50} color={INK}>الدمام</Plate>
      <Plate x={660} y={TOP} o={fadeIn(f, c1, 8)} size={56} color={C.glow} latin>1935 – 1937</Plate>
      {/* the company, in Arabic and in its original name (founder standards, 2026-12-16), over the dark sea */}
      <NamePlate x={660} y={TOP + 104} o={fadeIn(f, c1 + 8, 8)} size={44} ar={'ستاندرد أويل\nأوف كاليفورنيا'} en="Standard Oil Co. of California" />
      {/* the six wells and what they gave (no legend words: the icons are drawn plainly) */}
      <div style={{position: 'absolute', top: 1060, left: SAFE.left, right: SAFE.right - 80, display: 'flex', justifyContent: 'space-between', direction: 'ltr'}}>
        {RESULTS.map((r, i) => {
          const t = c1 + 6 + i * 4;
          const dim = tw(f, [c2, c2 + 10], [0, 1]);
          return (
            <div key={i} style={{width: 118, height: 150, borderRadius: 18, background: 'rgba(18,16,14,0.9)', border: `3px solid rgba(197,137,83,${0.5 - 0.25 * dim})`,
              opacity: fadeIn(f, t, 6) * (1 - 0.3 * dim), scale: String(pop(f, t, 10)), display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', gap: 6}}>
              <div style={{fontFamily: FONT.latin, fontWeight: 800, fontSize: 40, color: C.paper}}>{i + 1}</div>
              <svg width={70} height={60} viewBox="-35 -30 70 60">
                {r === 'x' ? <path d="M -16 -16 L 16 16 M 16 -16 L -16 16" stroke={C.red} strokeWidth={8} strokeLinecap="round" /> : (
                  <g>
                    <path d="M -10 -22 C -2 -8 6 0 6 10 a 16 16 0 0 1 -32 0 C -26 0 -18 -8 -10 -22 Z" fill="#6FA3C0" transform="translate(4,0)" />
                    <path d="M 16 2 C 20 9 24 13 24 18 a 8 8 0 0 1 -16 0 C 8 13 12 9 16 2 Z" fill="#2A1A10" stroke={C.glow} strokeWidth={2} />
                  </g>
                )}
              </svg>
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s03 the Bahrain layer: full there, scant here
export const D7Layers: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const z = keys(f, [[0, 1.45], [c1 - 6, 1.45], [p.dur, 1.7]], easeOut);
  const fx = keys(f, [[0, 250], [8, 250], [c1 - 4, 850]], easeOut), fy = keys(f, [[0, 640], [c1 - 4, 640], [p.dur, 650]]);
  const bit = keys(f, [[0, surfY(850)], [c1 - 6, surfY(850) + 30], [c1 + 10, BAH_TOP(850) + 12]], easeOut);
  const trickle = tw(f, [c1 + 10, c1 + 30], [0, 1]);
  const toS = (x: number, y: number) => [(x - fx) * z + 540, (y - fy) * z + 960];
  const bh = toS(230, surfY(230) - 120), dm = toS(850, bit);
  return (
    <AbsoluteFill style={{background: '#1C1512'}}>
      <Svg>
        <g transform={cam(z, fx, fy)}>
          <Section f={f} id="l" />
          <g transform={`translate(230,${surfY(230)})`}><Derrick1938 h={110} f={f} lit={0.5} id="bh" shed={false} /></g>
          <g transform={`translate(850,${surfY(850)})`}><Derrick1938 h={130} f={f} lit={0.5} id="dm" shed={false} /></g>
          <line x1={850} x2={850} y1={surfY(850)} y2={bit} stroke="#2A2522" strokeWidth={4} />
          <path d={`M 844 ${bit} L 856 ${bit} L 850 ${bit + 12} Z`} fill="#2A2522" />
          {trickle > 0 && Array.from({length: 4}).map((_, i) => {
            const a = ((f * 0.8 + i * 17) % 60) / 60;
            return <circle key={i} cx={850} cy={bit - a * (bit - surfY(850))} r={2.4} fill={OIL.crude} opacity={trickle * (1 - a)} />;
          })}
        </g>
      </Svg>
      <Vignette o={0.45} />
      <Plate x={Math.min(Math.max(bh[0], 330), 750)} y={Math.max(TOP + 120, bh[1] - 150)} o={fadeIn(f, 6, 8) * fadeOut(f, c1, 8)} size={46} color={INK}>البحرين · 1932</Plate>
      <Plate x={540} y={TOP} o={fadeIn(f, c1 - 4, 8)} size={46} color={INK}>الدمام</Plate>
      <Plate x={Math.min(dm[0] + 70, 820)} y={dm[1] - 40} anchor="left" o={fadeIn(f, c1 + 8, 8)} size={48} color={INK_HI}>≈ 600 م</Plate>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s04 San Francisco, early 1938: do we stop?
export const D7Office: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const z = keys(f, [[0, 1.0], [p.dur, 1.12]]);
  const glow = 1 - 0.4 * tw(f, [c1, c1 + 16], [0, 1]) + 0.04 * Math.sin(f / 3);
  const chairs = [[300, 1010], [250, 1110], [200, 1220], [780, 1010], [830, 1110], [880, 1220]];
  return (
    <AbsoluteFill style={{background: '#120C08'}}>
      <Svg>
        <defs>
          <linearGradient id="wall" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#2B1E15" /><stop offset="1" stopColor="#120C08" /></linearGradient>
          <linearGradient id="tbl" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#4A2E1C" /><stop offset="1" stopColor="#24160E" /></linearGradient>
        </defs>
        <g transform={cam(z, 540, 880)}>
          <rect x={-200} y={-200} width={1480} height={2400} fill="url(#wall)" />
          {Array.from({length: 9}).map((_, i) => <rect key={i} x={-80 + i * 150} y={120} width={6} height={760} fill="rgba(0,0,0,0.25)" />)}
          <BayWindow x={180} y={300} w={720} h={520} f={f} id="o" />
          <rect x={-200} y={880} width={1480} height={1400} fill="#1A110B" />
          <path d="M 340 960 L 740 960 L 980 1300 L 100 1300 Z" fill="url(#tbl)" stroke="#5C3B25" strokeWidth={4} />
          {chairs.map(([x, y], i) => (
            <rect key={i} x={x - 48} y={y - 110} width={96} height={130} rx={18} fill="#140D09" stroke="#2E2018" strokeWidth={3} />
          ))}
          <rect x={490} y={880} width={100} height={100} rx={16} fill="#140D09" stroke="#2E2018" strokeWidth={3} />
          <Spotlight cx={560} cy={1100} rx={330} ry={170} id="lamp" opacity={0.5 * glow} color="#F6D79A" />
          {/* ledger and papers in the lamp light */}
          <path d="M 470 1110 L 640 1100 L 660 1180 L 480 1192 Z" fill="#E9DFC6" />
          <line x1={560} x2={570} y1={1102} y2={1186} stroke="#B9AC90" strokeWidth={3} />
          {Array.from({length: 5}).map((_, i) => <line key={i} x1={490} x2={548} y1={1124 + i * 12} y2={1122 + i * 12} stroke={i === 4 ? '#B4472D' : '#8B826E'} strokeWidth={3} />)}
          {Array.from({length: 5}).map((_, i) => <line key={i} x1={582} x2={640} y1={1120 + i * 12} y2={1118 + i * 12} stroke={i > 2 ? '#B4472D' : '#8B826E'} strokeWidth={3} />)}
          <path d="M 680 1060 L 770 1056 L 776 1100 L 684 1104 Z" fill="#E4D6B3" transform="rotate(-8 730 1080)" />
          {/* banker's lamp */}
          <rect x={600} y={1040} width={10} height={50} fill="#8A6A3A" />
          <path d="M 560 1040 Q 605 1010 650 1040 Z" fill="#2F5A3C" stroke="#1C3524" strokeWidth={3} />
          <ellipse cx={605} cy={1092} rx={34} ry={8} fill="#8A6A3A" />
        </g>
      </Svg>
      <Vignette o={0.6} />
      <NamePlate x={540} y={TOP} o={fadeIn(f, 4, 8)} size={48} ar="سان فرانسيسكو" en="San Francisco" />
      <Plate x={540} y={TOP + 136} o={fadeIn(f, 10, 8)} size={36} color={C.glow}>مطلع 1938</Plate>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s07 the geologist: drill deeper
// Close on the field table: his section sheet (the Bahrain zone high, a deeper zone far below), his hand and pencil.
// The pencil hovers on the Bahrain zone, then draws the arrow down at «احفروا أعمق». No face.
export const D7Geologist: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c2 = at(p, 2);
  const arrow = tw(f, [c2 - 2, c2 + 18], [0, 1], easeOut);
  const SX = 230, SY = 330, SW = 620, SH = 800;
  const A0 = 310, A1 = 672; // arrow: Bahrain zone -> the deeper zone (sheet coordinates)
  const band = (t: number, b: number, fill: string, k: number) => <rect key={k} x={SX + 34} y={SY + t} width={SW - 68} height={b - t} fill={fill} />;
  const hover = 1 - tw(f, [c2 - 10, c2 - 2], [0, 1]);
  const tipX = SX + 300 + hover * 14 * Math.sin(f / 5);
  const tipY = SY + A0 + arrow * (A1 - A0) + hover * (8 * Math.cos(f / 5) - 4);
  const z = keys(f, [[0, 1.0], [p.dur, 1.1]]);
  return (
    <AbsoluteFill style={{background: '#2A1D14'}}>
      <Svg>
        <defs>
          <radialGradient id="tbl5" cx="0.55" cy="0.45" r="0.75"><stop offset="0" stopColor="#7A5A3A" /><stop offset="1" stopColor="#1E140D" /></radialGradient>
          <radialGradient id="lamp5" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stopColor="#FFE2A8" stopOpacity={0.35} /><stop offset="1" stopColor="#FFE2A8" stopOpacity={0} /></radialGradient>
        </defs>
        <g transform={cam(z, 540, 820)}>
          <rect x={-300} y={-300} width={1680} height={2600} fill="url(#tbl5)" />
          {Array.from({length: 9}).map((_, i) => <path key={i} d={`M -300 ${-200 + i * 260} L 1400 ${-120 + i * 260}`} stroke="rgba(25,16,10,0.25)" strokeWidth={5} />)}
          {/* the well map under the sheet: six marked wells */}
          <g transform="rotate(7 760 420)">
            <rect x={560} y={180} width={420} height={330} fill="#DCCDA8" stroke="#A8936A" strokeWidth={3} />
            <path d="M 600 470 C 680 380 760 420 820 330 C 860 270 930 260 960 220" stroke="#8C7A55" strokeWidth={3} fill="none" />
            {[[640, 300], [700, 260], [760, 300], [700, 360], [800, 380], [860, 300]].map(([x, y], i) => (
              <g key={i}><circle cx={x} cy={y} r={11} fill="none" stroke="#6E5A3C" strokeWidth={3} />
                <path d={`M ${x - 9} ${y - 9} L ${x + 9} ${y + 9} M ${x + 9} ${y - 9} L ${x - 9} ${y + 9}`} stroke={C.red} strokeWidth={3} /></g>
            ))}
          </g>
          {/* field helmet on the table */}
          <g transform="translate(150,1060)">
            <ellipse cx={0} cy={26} rx={150} ry={40} fill="#C9B48A" stroke="#7A6744" strokeWidth={4} />
            <path d="M -100 22 C -100 -90 100 -90 100 22 Z" fill="#D8C49A" stroke="#7A6744" strokeWidth={4} />
            <path d="M -100 10 C -40 26 40 26 100 10" stroke="#8C7A55" strokeWidth={12} fill="none" />
            <path d="M -60 -50 C -20 -70 30 -66 60 -44" stroke="rgba(255,240,210,0.6)" strokeWidth={8} fill="none" strokeLinecap="round" />
          </g>
          {/* the section sheet */}
          <g transform={`rotate(-3 ${SX + SW / 2} ${SY + SH / 2})`}>
            <rect x={SX + 10} y={SY + 14} width={SW} height={SH} fill="rgba(0,0,0,0.3)" />
            <rect x={SX} y={SY} width={SW} height={SH} fill="#EFE5CC" stroke="#B9A57E" strokeWidth={3} />
            {[band(70, 170, '#D9C29A', 0), band(170, 280, '#C8AE84', 1), band(280, 340, '#C99A55', 2), band(340, 560, '#B8B0A2', 3),
              band(560, 640, '#8C8273', 4), band(640, 704, '#E0B25A', 5), band(704, 760, '#7A7062', 6)]}
            {Array.from({length: 7}).map((_, i) => <line key={i} x1={SX + 34} x2={SX + SW - 34} y1={SY + [70, 170, 280, 340, 560, 640, 704][i]}
              y2={SY + [70, 170, 280, 340, 560, 640, 704][i]} stroke="#6E5A3C" strokeWidth={2} opacity={0.6} />)}
            <rect x={SX + 34} y={SY + 280} width={SW - 68} height={60} fill="none" stroke="#8C5A22" strokeWidth={3} strokeDasharray="10 8" />
            <path d={`M ${SX + 300} ${SY + A0} L ${tipX} ${tipY}`} stroke={C.red} strokeWidth={9} strokeLinecap="round" opacity={arrow > 0.02 ? 1 : 0} />
            {arrow > 0.9 && <path d={`M ${SX + 274} ${SY + A1 - 26} L ${SX + 300} ${SY + A1 + 6} L ${SX + 326} ${SY + A1 - 26}`} stroke={C.red} strokeWidth={9}
              fill="none" strokeLinecap="round" strokeLinejoin="round" opacity={tw(f, [c2 + 14, c2 + 18], [0, 1])} />}
            <ellipse cx={SX + SW / 2} cy={SY + SH / 2} rx={SW * 0.7} ry={SH * 0.6} fill="url(#lamp5)" />
            <g transform={`translate(${tipX},${tipY})`}><DraftingHand s={1.25} /></g>
          </g>
        </g>
      </Svg>
      <Vignette o={0.6} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s08 the strike: deeper than every earlier well (1,440 m), then oil
export const D7Strike: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const cut = c2 - 3;
  const reach = endOf(p, 1);
  const k = tw(f, [c1 - 4, reach], [0, 1], easeOut);
  const bit = BAH_TOP(850) + 12 + (ARAB_TOP(850) + 10 - (BAH_TOP(850) + 12)) * k;
  const depth = Math.round(600 + 840 * k);
  const arab = tw(f, [reach - 4, reach + 8], [0, 1]);
  const rise = tw(f, [reach, cut], [0, 1]);
  const A = f < cut;
  const z = keys(f, [[0, 1.5], [c1, 1.55], [cut, 1.75]]);
  const fy = keys(f, [[0, 660], [cut, 760]], easeOut);
  const flash = Math.max(0, 1 - Math.abs(f - cut) / 6);
  return (
    <AbsoluteFill style={{background: '#1C1512'}}>
      {A ? (
        <>
          <Svg>
            <g transform={cam(z, 850, fy)}>
              <Section f={f} id="st" arab={arab} />
              <g transform={`translate(850,${surfY(850)})`}><Derrick1938 h={130} f={f} lit={0.5} id="st7" shed={false} /></g>
              <line x1={850} x2={850} y1={surfY(850)} y2={bit} stroke="#2A2522" strokeWidth={4} />
              <path d={`M 844 ${bit} L 856 ${bit} L 850 ${bit + 12} Z`} fill="#2A2522" />
              {rise > 0 && <line x1={850} x2={850} y1={bit} y2={bit - (bit - surfY(850)) * rise} stroke={OIL.amberLit} strokeWidth={5} />}
              <line x1={900} x2={940} y1={BAH_TOP(850)} y2={BAH_TOP(850)} stroke={C.paper} strokeWidth={2} opacity={0.7} />
            </g>
          </Svg>
          <Vignette o={0.45} />
          {/* right of the derrick: its crown rises into a centred counter as the camera pushes in */}
          <div style={{position: 'absolute', top: TOP + 10, left: 585, right: SAFE.right, textAlign: 'center', direction: 'rtl', whiteSpace: 'nowrap', opacity: fadeIn(f, c1 - 2, 6)}}>
            <span style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 104, color: arab > 0.5 ? INK_HI : INK}}>{depth.toLocaleString('en-US')}</span>
            <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 60, color: arab > 0.5 ? INK_HI : INK, marginRight: 12}}>م</span>
          </div>
        </>
      ) : (
        <>
          <Svg>
            <g transform={cam(keys(f, [[cut, 1.08], [p.dur, 1.0]]), 540, 960)}>
              <DesertSky id="s6" horizon={1110} mood="dusk" sun={[230, 1050]} />
              <DesertGround id="s6" horizon={1110} f={f} />
              <g transform="translate(560,1330)">
                <Derrick1938 h={980} f={f} lit={0.9} gas={1} id="s6d" />
                {/* the flow line from the wellhead: the oil flows (no gusher: the photographs show gas blowing sideways) */}
                <path d="M 200 -34 L 700 -34" stroke="#3B3632" strokeWidth={20} strokeLinecap="round" />
                <path d="M 200 -34 L 700 -34" stroke={OIL.amberLit} strokeWidth={8} strokeDasharray="28 20" strokeDashoffset={-f * 5}
                  opacity={tw(f, [cut + 2, cut + 12], [0, 1])} />
                <rect x={180} y={-58} width={30} height={48} rx={6} fill="#57524C" stroke="#2A2522" strokeWidth={3} />
              </g>
            </g>
          </Svg>
          <Vignette o={0.45} />
          <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.65) 0%, rgba(5,6,8,0) 24%)'}} />
          <Plate x={470} y={TOP} anchor="right" o={fadeIn(f, cut + 4, 6)} size={62} color={INK_HI}>4 مارس 1938</Plate>
          <Plate x={470} y={TOP + 100} anchor="right" o={fadeIn(f, cut + 12, 6)} size={44} color={INK}>
            <span style={{fontFamily: FONT.latin, fontWeight: 800}}>1,585</span> برميل يوميًا</Plate>
        </>
      )}
      <AbsoluteFill style={{background: '#FFE3A8', opacity: flash * 0.75}} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s09 the next year: the king turns the valve
export const D7Valve: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  // two phrases (v3: «ثم أدار الملك عبد العزيز ⏸ صمام أول ناقلة…»): the wheel turns on the first, the cut on the second
  const n = Math.max(2, p.cues.length);
  const c1 = n >= 3 ? at(p, 1) : at(p, 0) + 6, c2 = at(p, n - 1);
  const cut = c2 - 2;
  const rot = keys(f, [[c1 - 4, 0], [cut, 75]], easeOut);
  const A = f < cut;
  const R = 250, W0: [number, number] = [580, 780];
  const flow = tw(f, [cut + 4, p.dur], [0, 1]);
  return (
    <AbsoluteFill style={{background: '#16110D'}}>
      {A ? (
        <>
          <Svg>
            <defs>
              <radialGradient id="vbg" cx="0.75" cy="0.3" r="0.9"><stop offset="0" stopColor="#6B4A2E" /><stop offset="1" stopColor="#120D09" /></radialGradient>
            </defs>
            <g transform={cam(keys(f, [[0, 1.12], [cut, 1.0]]), 560, 860)}>
              <rect x={-300} y={-300} width={1680} height={2600} fill="url(#vbg)" />
              <rect x={-300} y={1080} width={1680} height={60} fill="#2A2522" />
              <g transform={`translate(${W0[0]},${W0[1]})`}>
                <ValveWheel r={R} rot={rot} />
                <g transform={`rotate(${rot}) translate(${R * Math.cos((205 * Math.PI) / 180)},${R * Math.sin((205 * Math.PI) / 180)}) rotate(-25)`}>
                  <SleeveHand s={1.05} />
                </g>
              </g>
            </g>
          </Svg>
          <Vignette o={0.6} />
          <Plate x={540} y={TOP} o={fadeIn(f, c1, 8)} size={46}>1 مايو 1939 · رأس تنورة</Plate>
        </>
      ) : (
        <>
          <Svg>
            <g transform={cam(keys(f, [[cut, 1.06], [p.dur, 1.0]]), 540, 960)}>
              <DesertSky id="rt" horizon={930} mood="dawn" sun={[860, 880]} />
              <rect x={-200} y={930} width={1480} height={1400} fill="#24495A" />
              {Array.from({length: 12}).map((_, i) => {
                const y = 950 + i * i * 6;
                const off = ((f * (0.8 + i * 0.1)) % 140) - 140;
                return <path key={i} d={Array.from({length: 12}).map((__, k) => `M ${off + k * 140 - 100} ${y} q 18 -6 36 0`).join(' ')} stroke="rgba(255,230,200,0.25)" strokeWidth={2 + i * 0.3} fill="none" />;
              })}
              {/* the pier and its pipeline */}
              <path d="M 640 1000 L 1300 1000 L 1300 1030 L 640 1030 Z" fill="#3A2E26" />
              {Array.from({length: 9}).map((_, i) => <rect key={i} x={660 + i * 70} y={1030} width={10} height={90} fill="#2A221C" />)}
              <line x1={680} x2={1300} y1={990} y2={990} stroke="#5E5249" strokeWidth={12} />
              <line x1={680} x2={1300} y1={990} y2={990} stroke={OIL.amberLit} strokeWidth={6} strokeDasharray="30 26"
                strokeDashoffset={-f * 3} opacity={flow} />
              <g transform="translate(400,1010)"><Tanker1930s L={720} lit={0.7} /></g>
              <path d="M 40 1012 Q 400 1030 760 1012" stroke="rgba(0,0,0,0.25)" strokeWidth={6} fill="none" />
            </g>
          </Svg>
          <Vignette o={0.45} />
          <Plate x={540} y={TOP} o={1} size={46} color={INK}>1 مايو 1939 · رأس تنورة</Plate>
          <NamePlate x={400} y={1076} o={fadeIn(f, cut + 8, 8)} size={42} ar="دي. جي. سكوفيلد" en="D.G. Scofield" />
        </>
      )}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s10 from that well, the oil age we live in
// 1938 in sepia, then dusk turns to night and a modern city grows on the horizon behind the old derrick (generic,
// no real building). Counter 1938 -> 1982 (production years, S4), «أكثر من 32 مليون برميل» (S4, S6, S7).
export const D7Legacy: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const year = Math.round(1938 + 44 * tw(f, [4, c1 + 4], [0, 1]));
  const sep = 1 - tw(f, [c1 - 6, c1 + 18], [0, 1]);
  const city = tw(f, [c1 - 8, c2 + 20], [0, 1]);
  const night = tw(f, [c1 - 12, c2 + 10], [0, 1]);
  const c3 = c2, p32 = at(p, 0) + 24;
  const z = keys(f, [[0, 1.12], [p.dur, 1.0]]);
  const H = 1080, DX = 790;
  return (
    <AbsoluteFill style={{background: '#100C09'}}>
      <AbsoluteFill style={{filter: `sepia(${0.85 * sep}) saturate(${1 - 0.3 * sep})`}}>
        <Svg>
          <defs>
            <linearGradient id="nt8" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0" stopColor="#070B16" /><stop offset="0.7" stopColor="#16213A" /><stop offset="1" stopColor="#3A3550" />
            </linearGradient>
          </defs>
          <g transform={cam(z, 540, 900)}>
            <DesertSky id="lg" horizon={H} mood="dusk" sun={[300, 1030 + 90 * night]} />
            <rect x={-300} y={-300} width={1680} height={H + 300} fill="url(#nt8)" opacity={0.9 * night} />
            {Array.from({length: 40}).map((_, i) => (
              <circle key={i} cx={-100 + random(`st8${i}`) * 1280} cy={-60 + random(`su8${i}`) * 560} r={1.6} fill="#F6EBD0" opacity={night * (0.3 + 0.5 * random(`sv8${i}`))} />
            ))}
            <Skyline horizon={H} rise={city} f={f} id="lg" />
            <DesertGround id="lg" horizon={H} f={f} />
            <rect x={-300} y={H} width={1680} height={1400} fill="#0B1020" opacity={0.55 * night} />
            <g transform={`translate(${DX},1200)`}><Derrick1938 h={560} f={f} lit={0.75 * (1 - night) + 0.2} steel={night > 0.5 ? '#151515' : '#2B2826'} id="lgd" /></g>
          </g>
        </Svg>
      </AbsoluteFill>
      <Vignette o={0.5} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.6) 0%, rgba(5,6,8,0) 24%)'}} />
      <div style={{position: 'absolute', top: TOP, width: '100%', textAlign: 'center', direction: 'ltr', fontFamily: FONT.latin, fontWeight: 900,
        fontSize: 96, color: mix(INK, C.paper, night * 1.6 - 0.3), opacity: fadeIn(f, 2, 6)}}>
        1938 – <span style={{color: mix(INK_HI, C.glow, night * 1.6 - 0.3)}}>{year}</span>
      </div>
      <div style={{position: 'absolute', left: 540, top: TOP + 140, translate: '-50% 0', scale: String(pop(f, p32, 10))}}>
        <Plate x={0} y={0} o={fadeIn(f, p32, 6)} size={50} color={mix(INK_HI, C.glow, night * 1.6 - 0.3)}>أكثر من <span style={{fontFamily: FONT.latin, fontWeight: 800}}>32</span> مليون برميل</Plate>
      </div>
      <Plate x={DX} y={500} o={fadeIn(f, c3 - 2, 8)} size={40} color={C.paper}>بئر الدمام رقم 7</Plate>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s05 the geologist and his guide, in the field
// Golden hour on a dune crest, the sun low behind them (backlit, rim light, long shadows; no faces): Steineke beside his
// plane table and alidade, a notebook in hand; Khamis bin Rimthan in thobe, ghutra and agal, a camel stick. On his
// name his right arm rises and points at the horizon, and a route of light runs from landmark to landmark.
// Sources for the roles: Aramco Elements 2025, AramcoWorld 1984, Saudipedia, AAPG (research/sources.md S11-S14).
const ROUTE: [number, number][] = [[742, 1196], [800, 1168], [848, 1146], [905, 1118], [962, 1094], [1004, 1074]];
const along = (pts: [number, number][], t: number) => {
  const n = pts.length - 1, u = Math.min(n - 1e-6, Math.max(0, t * n)), i = Math.floor(u), k = u - i;
  return [pts[i][0] + (pts[i + 1][0] - pts[i][0]) * k, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * k];
};

const Acacia: React.FC<{x: number; y: number; s?: number; fill?: string}> = ({x, y, s = 1, fill = '#3A2618'}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <path d="M -3 0 L 3 0 L 2 -30 L 12 -44 L 9 -46 L 0 -36 L -9 -48 L -12 -46 L -2 -30 Z" fill={fill} />
    <path d="M -46 -46 C -40 -62 -12 -66 0 -60 C 14 -68 44 -62 50 -46 C 30 -40 -26 -40 -46 -46 Z" fill={fill} />
  </g>
);

export const D7Guide: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c2 = at(p, 2);
  const HZ = 1060;
  const z = keys(f, [[0, 1.0], [p.dur, 1.08]]);
  const fx = keys(f, [[0, 520], [p.dur, 590]]), fy = keys(f, [[0, 1010], [p.dur, 1040]]);
  const toS = (x: number, y: number) => [(x - fx) * z + 540, (y - fy) * z + 960];
  const ST: [number, number] = [372, 1236], KH: [number, number] = [652, 1242];
  const point = keys(f, [[0, 74], [c2 - 2, 74], [c2 + 14, -10]], easeOut);
  const route = tw(f, [c2 + 8, p.dur - 4], [0, 1], easeOut);
  const st = toS(ST[0], ST[1] - 480), kh = toS(KH[0], KH[1] - 470);
  return (
    <AbsoluteFill style={{background: '#1C120B'}}>
      <Svg>
        <defs>
          <linearGradient id="dn5" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor="#6B4128" /><stop offset="0.25" stopColor="#3E2416" /><stop offset="1" stopColor="#1A0F08" />
          </linearGradient>
          <linearGradient id="md5" x1="0" x2="1" y1="0" y2="0">
            <stop offset="0" stopColor="#E9A866" /><stop offset="1" stopColor="#B9774C" />
          </linearGradient>
        </defs>
        <g transform={cam(z, fx, fy)}>
          <DesertSky id="gd" horizon={HZ} mood="dusk" sun={[214, 1004]} />
          {/* far escarpment in the haze, then the mid dunes catching the low sun */}
          <path d={`M -300 ${HZ} L -300 ${HZ - 40} L 60 ${HZ - 52} L 120 ${HZ - 78} L 330 ${HZ - 84} L 380 ${HZ - 56} L 640 ${HZ - 50} L 700 ${HZ - 70} L 860 ${HZ - 74} L 930 ${HZ - 46} L 1400 ${HZ - 38} L 1400 ${HZ} Z`}
            fill="#8C5E55" opacity={0.55} />
          <path d={`M 940 ${HZ - 4} C 970 ${HZ - 34} 1010 ${HZ - 40} 1040 ${HZ - 8} Z`} fill="#6E4636" opacity={0.8} />
          <rect x={-300} y={HZ} width={1800} height={400} fill="url(#md5)" />
          {[0, 1, 2, 3].map((i) => (
            <path key={i} d={`M -300 ${HZ + 40 + i * 40} C ${100 + i * 60} ${HZ + 10 + i * 40} ${500 - i * 40} ${HZ + 70 + i * 36} 1500 ${HZ + 30 + i * 44}`}
              stroke="rgba(120,62,30,0.35)" strokeWidth={10 + i * 4} fill="none" />
          ))}
          <Acacia x={846} y={1150} s={0.7} />
          <path d="M 892 1120 C 896 1106 912 1100 924 1106 C 930 1112 930 1118 926 1122 Z" fill="#4A2C1B" />
          {/* the route the guide reads in the land: landmark to landmark */}
          {Array.from({length: 22}).map((_, i) => {
            const t = i / 21;
            if (t > route) return null;
            const [x, y] = along(ROUTE, t);
            return <circle key={i} cx={x} cy={y} r={3.4 - 1.4 * t} fill="#FFE2A8" opacity={0.85 * (0.5 + 0.5 * Math.sin(f / 4 - i))} />;
          })}
          {route > 0.98 && <circle cx={ROUTE[5][0]} cy={ROUTE[5][1]} r={10 + 3 * Math.sin(f / 3)} fill="none" stroke="#FFE2A8" strokeWidth={2} opacity={0.7} />}
          {/* the foreground crest, in shadow toward us, its edge lit */}
          <path d="M -300 1296 C 60 1258 260 1234 420 1236 C 560 1238 660 1244 780 1248 C 920 1254 1100 1282 1400 1330 L 1400 2300 L -300 2300 Z" fill="url(#dn5)" />
          <path d="M -300 1296 C 60 1258 260 1234 420 1236 C 560 1238 660 1244 780 1248 C 920 1254 1100 1282 1400 1330" stroke="#F2B95E" strokeWidth={4} fill="none" opacity={0.75} />
          {Array.from({length: 9}).map((_, i) => (
            <path key={i} d={`M ${-200 + i * 170} ${1330 + i * 26} q 90 -10 180 0`} stroke="rgba(242,185,94,0.14)" strokeWidth={3} fill="none" />
          ))}
          {/* the geologist with his plane table, then the guide */}
          <g transform={`translate(${ST[0]},${ST[1]})`}>
            <CastShadow paths={STEINEKE} />
            <g transform="translate(-150,0)"><CastShadow paths={PLANE_TABLE} /><PlaneTable id="g5" /></g>
            <GeologistFigure id="g5" />
          </g>
          <g transform={`translate(${KH[0]},${KH[1]})`}>
            <CastShadow paths={KHAMIS} />
            <GuideFigure id="k5" point={point} f={f} />
          </g>
          {/* drifting sand in the low light */}
          {Array.from({length: 30}).map((_, i) => {
            const x = ((random(`ds5${i}`) * 1500 + f * (1.4 + random(`dv5${i}`))) % 1500) - 200;
            const y = 1080 + random(`dy5${i}`) * 300 + 6 * Math.sin(f / 10 + i);
            return <circle key={i} cx={x} cy={y} r={1.4 + random(`dr5${i}`) * 1.8} fill="#FFE2B0" opacity={0.25 + 0.3 * random(`do5${i}`)} />;
          })}
        </g>
      </Svg>
      <Vignette o={0.55} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.55) 0%, rgba(5,6,8,0) 22%)'}} />
      <NamePlate x={Math.max(290, st[0])} y={TOP + 80} o={fadeIn(f, 4, 8)} size={54} role="كبير الجيولوجيين" ar="ماكس ستاينكي" en="Max Steineke" tone="dark" />
      <NamePlate x={Math.min(640, kh[0])} y={TOP + 300} o={fadeIn(f, c2, 8)} size={54} role="الدليل" ar="خميس بن رمثان العجمي" tone="dark" />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s06 science that reads the rocks, know-how that reads the land
// Split frame. Top: the geologist's hand draws the bedding of a sunlit outcrop into his field notebook as the layers
// light up. Bottom: the guide's hand points across the dunes and a route of light runs from landmark to landmark.
// The two halves are joined by one line of light at the end.
const BEDS = [232, 300, 352, 436, 494, 566]; // bedding lines on the outcrop (y at x = 0)
const NB = {x: 560, y: 640, w: 420, h: 240}; // notebook page (top panel)

export const D7GuideClose: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const SEAM = 905;
  const sketch = tw(f, [4, c1 - 2], [0, 1]);
  const lines = BEDS.length - 1;
  const li = Math.min(lines - 1, Math.floor(sketch * lines)), lk = sketch * lines - li;
  const tip: [number, number] = [NB.x + 30 + (NB.w - 60) * (sketch >= 1 ? 1 : lk), NB.y + 34 + li * 40];
  const route = tw(f, [c1 + 4, p.dur - 16], [0, 1], easeOut);
  const join = tw(f, [p.dur - 20, p.dur - 6], [0, 1]);
  const zt = keys(f, [[0, 1.0], [p.dur, 1.06]]), zb = keys(f, [[0, 1.06], [p.dur, 1.0]]);
  const RT: [number, number][] = [[470, 1392], [560, 1300], [640, 1236], [760, 1226], [860, 1210], [940, 1196]];
  return (
    <AbsoluteFill style={{background: '#120C08'}}>
      <Svg>
        <defs>
          <clipPath id="cp6t"><rect x={0} y={0} width={1080} height={SEAM} /></clipPath>
          <clipPath id="cp6b"><rect x={0} y={SEAM} width={1080} height={1920 - SEAM} /></clipPath>
          <linearGradient id="sk6" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#3B2A3C" /><stop offset="1" stopColor="#E7A262" /></linearGradient>
          <linearGradient id="sb6" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#4A3446" /><stop offset="0.7" stopColor="#D98C55" /><stop offset="1" stopColor="#F2B271" /></linearGradient>
        </defs>
        {/* top: the outcrop and the notebook */}
        <g clipPath="url(#cp6t)">
          <g transform={`translate(540,${SEAM / 2}) scale(${zt}) translate(-540,${-SEAM / 2})`}>
            <rect x={-200} y={-200} width={1480} height={420} fill="url(#sk6)" />
            <path d="M -200 210 L 80 196 L 140 176 L 420 170 L 470 186 L 760 178 L 820 160 L 1280 170 L 1280 1100 L -200 1100 Z" fill="#7E5236" />
            {BEDS.slice(0, -1).map((y, i) => (
              <path key={i} d={`M -200 ${y + 8} L 1280 ${y - 22} L 1280 ${BEDS[i + 1] - 22} L -200 ${BEDS[i + 1] + 8} Z`}
                fill={['#B7804F', '#9C6A44', '#C79462', '#8E5F3E', '#B98656'][i]} opacity={0.95} />
            ))}
            {BEDS.map((y, i) => {
              const k = tw(f, [4 + i * 5, 16 + i * 5], [0, 1]);
              return <path key={i} d={`M -200 ${y + 8} L ${-200 + 1480 * k} ${y + 8 - 30 * k}`} stroke="#FFD58F" strokeWidth={4} opacity={0.85} />;
            })}
            <path d="M -200 600 C 200 590 600 620 1280 600 L 1280 1100 L -200 1100 Z" fill="#3A2416" />
          </g>
          <g transform={`rotate(-6 ${NB.x + NB.w / 2} ${NB.y + NB.h / 2})`}>
            <rect x={NB.x + 10} y={NB.y + 14} width={NB.w} height={NB.h} fill="rgba(0,0,0,0.35)" />
            <rect x={NB.x} y={NB.y} width={NB.w} height={NB.h} fill="#EDE2C6" stroke="#A8936A" strokeWidth={3} />
            <line x1={NB.x + NB.w / 2} x2={NB.x + NB.w / 2} y1={NB.y} y2={NB.y + NB.h} stroke="#C8B48A" strokeWidth={3} />
            {Array.from({length: lines}).map((_, i) => {
              const k = i < li ? 1 : i === li ? (sketch >= 1 ? 1 : lk) : 0;
              return <path key={i} d={`M ${NB.x + 30} ${NB.y + 34 + i * 40} L ${NB.x + 30 + (NB.w - 60) * k} ${NB.y + 34 + i * 40 - 4 * k}`}
                stroke="#5E4A30" strokeWidth={3} />;
            })}
            <g transform={`translate(${tip[0]},${tip[1]})`}><DraftingHand s={0.62} /></g>
          </g>
        </g>
        {/* bottom: the dunes, the landmarks, the guide's hand */}
        <g clipPath="url(#cp6b)">
          <g transform={`translate(540,${(SEAM + 1920) / 2}) scale(${zb}) translate(-540,${-(SEAM + 1920) / 2})`}>
            <rect x={-200} y={SEAM - 100} width={1480} height={420} fill="url(#sb6)" />
            <circle cx={170} cy={1182} r={52} fill="#FFF0C8" opacity={0.9} />
            <path d="M -200 1214 C 120 1196 300 1206 520 1200 C 700 1194 860 1186 1280 1200 L 1280 2200 L -200 2200 Z" fill="#C88A55" />
            <path d="M 880 1202 C 900 1174 950 1166 990 1196 Z" fill="#8A5636" />
            <Acacia x={640} y={1240} s={1.05} fill="#3A2618" />
            <path d="M 740 1236 C 744 1214 770 1206 786 1214 C 794 1222 794 1232 788 1238 Z" fill="#5A3622" />
            {[0, 1, 2, 3].map((i) => (
              <path key={i} d={`M -200 ${1270 + i * 70} C 200 ${1240 + i * 70} 600 ${1300 + i * 66} 1280 ${1250 + i * 76}`} stroke="rgba(110,60,30,0.35)" strokeWidth={12 + i * 6} fill="none" />
            ))}
            {Array.from({length: 26}).map((_, i) => {
              const t = i / 25;
              if (t > route) return null;
              const [x, y] = along(RT, t);
              return <circle key={i} cx={x} cy={y} r={5 - 2.6 * t} fill="#FFE2A8" opacity={0.9 * (0.55 + 0.45 * Math.sin(f / 4 - i))} />;
            })}
            <g transform="translate(330,1470) rotate(-36)"><GuideHand s={0.9} /></g>
          </g>
        </g>
      </Svg>
      {/* the seam: science and know-how joined by one line of light */}
      <div style={{position: 'absolute', top: SEAM - 2, left: 540, translate: '-50% 0', height: 4 + 4 * join, width: 1080 * (0.2 + 0.8 * join),
        background: `linear-gradient(90deg, rgba(242,185,94,0), #FFE2A8 50%, rgba(242,185,94,0))`, opacity: 0.5 + 0.5 * join,
        boxShadow: `0 0 ${30 * join}px rgba(255,214,150,${0.8 * join})`}} />
      <Vignette o={0.5} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s11 the question that ends the story
// The 1938 derrick alone at last light, slow push-in, the question in two lines. Then the held pause and the dip to
// black (scene `hold` + `fade_out`, sfx nfq_breath): the story ends here, apart from the short outro.
export const D7Question: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1);
  const lines = (p.onscreen?.[0]?.text ?? 'فهل كانت حظًّا…\nأم إصرارًا؟').split('\n');
  const z = keys(f, [[0, 1.0], [p.dur, 1.1]]);
  return (
    <AbsoluteFill style={{background: '#0E0A08'}}>
      <Svg>
        <g transform={cam(z, 540, 1020)}>
          <DesertSky id="q11" horizon={1180} mood="dusk" sun={[300, 1200]} />
          <DesertGround id="q11" horizon={1180} f={f} tone={1} />
          <g transform="translate(560,1380)"><Derrick1938 h={720} f={f} lit={0.45} steel="#1E1A17" id="q11d" /></g>
        </g>
      </Svg>
      <Vignette o={0.65} />
      <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.7) 0%, rgba(5,6,8,0) 34%)'}} />
      <div style={{position: 'absolute', top: TOP + 40, width: '100%', textAlign: 'center', direction: 'rtl', fontFamily: FONT.display, fontWeight: 700,
        lineHeight: 1.3}}>
        {lines.map((l, i) => {
          const t0 = i === 0 ? at(p, 0) : c1;
          return <div key={i} style={{fontSize: i === 0 ? 66 : 72, color: i === 0 ? C.paper : '#F4D49A', opacity: fadeIn(f, t0 - 2, 8),
            translate: `0 ${tw(f, [t0 - 2, t0 + 10], [16, 0])}px`}}>{l}</div>;
        })}
      </div>
    </AbsoluteFill>
  );
};
