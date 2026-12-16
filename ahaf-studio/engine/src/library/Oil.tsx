// EP.002 assets (Dammam No. 7, 1938): drawn in the channel style from the visual references recorded in
// docs/visual-references.md (1938 photographs, public domain on Wikimedia Commons). No faces of real people: the king
// is a hand on the valve, the geologist is seen from behind.
import React from 'react';
import {random} from 'remotion';
import {C} from '../theme';

// ------------------------------------------------------------------ sky and ground
export const DesertSky: React.FC<{id: string; horizon: number; mood?: 'dusk' | 'dawn' | 'noon'; sun?: [number, number]}> = ({
  id, horizon, mood = 'dusk', sun = [780, horizon - 70],
}) => {
  const top = mood === 'dusk' ? '#2C2740' : mood === 'dawn' ? '#33405A' : '#6E8FA8';
  const mid = mood === 'dusk' ? '#B8634A' : mood === 'dawn' ? '#C98A6A' : '#B9C7CC';
  const low = mood === 'dusk' ? '#F2B271' : mood === 'dawn' ? '#F4C995' : '#E9DCC0';
  return (
    <g>
      <defs>
        <linearGradient id={`sky${id}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor={top} /><stop offset={0.62 * (horizon / 1920)} stopColor={mid} /><stop offset={horizon / 1920} stopColor={low} />
        </linearGradient>
        <radialGradient id={`sun${id}`} cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#FFF1C9" stopOpacity={0.95} /><stop offset="0.18" stopColor="#FBD38C" stopOpacity={0.7} />
          <stop offset="1" stopColor="#F2B271" stopOpacity={0} />
        </radialGradient>
      </defs>
      <rect x={-600} y={-600} width={2280} height={horizon + 600} fill={`url(#sky${id})`} />
      <ellipse cx={sun[0]} cy={sun[1]} rx={520} ry={360} fill={`url(#sun${id})`} />
      <circle cx={sun[0]} cy={sun[1]} r={58} fill="#FFF0C8" opacity={0.92} />
      {/* high thin clouds, lit from below */}
      {[0, 1, 2].map((i) => (
        <path key={i} d={`M ${-100 + i * 380} ${horizon - 520 + i * 90} q 180 -28 420 -6 q -200 26 -420 6 z`} fill="#F7C79A" opacity={0.28 - i * 0.05} />
      ))}
    </g>
  );
};

/** Flat Eastern Province desert with the low Dammam dome hills (Jabal Dhahran) on the horizon. */
export const DesertGround: React.FC<{id: string; horizon: number; f: number; hills?: boolean; tone?: number}> = ({id, horizon, f, hills = true, tone = 0}) => (
  <g>
    <defs>
      <linearGradient id={`gr${id}`} x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor={tone ? '#8B6A4E' : '#C99B6A'} /><stop offset="0.35" stopColor={tone ? '#6E5240' : '#B5865A'} />
        <stop offset="1" stopColor={tone ? '#3E2E24' : '#7A5639'} />
      </linearGradient>
    </defs>
    {hills && (
      <path d={`M -600 ${horizon} C -200 ${horizon - 30} 0 ${horizon - 74} 200 ${horizon - 60} S 520 ${horizon - 20} 700 ${horizon - 40} S 1000 ${horizon - 66} 1700 ${horizon}`}
        fill="#9A7155" opacity={0.85} />
    )}
    <rect x={-600} y={horizon} width={2280} height={2400} fill={`url(#gr${id})`} />
    {/* wind ripples and scattered stones, drifting very slowly */}
    {Array.from({length: 26}).map((_, i) => {
      const y = horizon + 14 + Math.pow(i / 25, 1.7) * 1100;
      const w = 60 + i * 9;
      const x = ((random(`rp${id}${i}`) * 1400 + f * 0.15 * (1 + i / 20)) % 1500) - 260;
      return <path key={i} d={`M ${x} ${y} q ${w / 2} -${2 + i * 0.25} ${w} 0`} stroke="rgba(255,226,180,0.22)" strokeWidth={1.5 + i * 0.12} fill="none" />;
    })}
    {Array.from({length: 18}).map((_, i) => {
      const y = horizon + 30 + Math.pow(random(`st${id}${i}`), 1.4) * 1000;
      const x = random(`sx${id}${i}`) * 1240 - 80;
      const r = 2 + (y - horizon) * 0.012;
      return <ellipse key={i} cx={x} cy={y} rx={r * 1.6} ry={r * 0.7} fill="#5C412E" opacity={0.55} />;
    })}
  </g>
);

// ------------------------------------------------------------------ the 1938 derrick (reference: Dammam No. 7, 1938)
/**
 * Lattice steel derrick, tapering, with crown block, monkey board, ladder, concrete cellar block and the
 * corrugated-roof engine shed at its foot. Origin: centre of the derrick floor; h = height in px.
 * lit: 0..1 warm rim light from the sun side (right); gas/oil: plume strength 0..1.
 */
export const Derrick1938: React.FC<{h: number; f: number; lit?: number; gas?: number; oil?: number; steel?: string; id: string; shed?: boolean}> = ({
  h, f, lit = 0.6, gas = 0, oil = 0, steel = '#2B2826', id, shed = true,
}) => {
  const wb = h * 0.34, wt = h * 0.075; // base and top widths
  const levels = 11;
  const lx = (t: number, side: -1 | 1) => side * (wb / 2 + (wt / 2 - wb / 2) * t);
  const ly = (t: number) => -h * t;
  const sw = Math.max(1.2, h / 260);
  const rim = `rgba(255,214,150,${0.25 + 0.6 * lit})`;
  const girts: React.ReactNode[] = [];
  for (let i = 0; i <= levels; i++) {
    const t = i / levels, t2 = (i + 1) / levels;
    girts.push(<line key={`g${i}`} x1={lx(t, -1)} x2={lx(t, 1)} y1={ly(t)} y2={ly(t)} stroke={steel} strokeWidth={sw} />);
    if (i < levels) {
      girts.push(<line key={`a${i}`} x1={lx(t, -1)} y1={ly(t)} x2={lx(t2, 1)} y2={ly(t2)} stroke={steel} strokeWidth={sw * 0.8} />);
      girts.push(<line key={`b${i}`} x1={lx(t, 1)} y1={ly(t)} x2={lx(t2, -1)} y2={ly(t2)} stroke={steel} strokeWidth={sw * 0.8} />);
    }
  }
  const puffs = gas > 0 ? Array.from({length: 16}).map((_, i) => {
    const age = ((f * 0.9 + i * 11) % 170) / 170;
    const x = h * 0.04 + age * h * 0.95 + Math.sin(i * 2.3 + f / 30) * h * 0.02;
    const y = -h * 0.62 - age * h * 0.32 + Math.sin(i) * h * 0.03;
    const r = h * (0.04 + age * 0.17);
    return <circle key={i} cx={x} cy={y} r={r} fill={i % 3 ? '#2E2A28' : '#45403B'} opacity={gas * (1 - age) * 0.55} />;
  }) : null;
  const spray = oil > 0 ? (
    <g opacity={oil}>
      <path d={`M ${-h * 0.012} ${-h * 0.02} L ${-h * 0.03} ${-h * 1.02} L ${h * 0.03} ${-h * 1.02} L ${h * 0.012} ${-h * 0.02} Z`} fill="#16110D" />
      {Array.from({length: 22}).map((_, i) => {
        const a = ((f * 1.6 + i * 9) % 60) / 60;
        const dx = (random(`sp${id}${i}`) - 0.5) * h * 0.5 * a;
        const y = -h * 1.0 + a * h * 0.55 + a * a * h * 0.3;
        return <circle key={i} cx={dx} cy={y} r={h * (0.008 + 0.012 * (1 - a))} fill="#1D1510" opacity={1 - a * 0.7} />;
      })}
      <ellipse cx={0} cy={-h * 1.03} rx={h * 0.07} ry={h * 0.03} fill="#1D1510" />
    </g>
  ) : null;
  return (
    <g>
      {/* long evening shadow */}
      <path d={`M ${-wb / 2} 0 L ${wb / 2} 0 L ${-h * 0.9} ${h * 0.18} L ${-h * 1.05} ${h * 0.16} Z`} fill="rgba(40,24,14,0.28)" />
      {shed && (
        <g transform={`translate(${-wb * 0.55},0)`}>
          {/* engine shed: corrugated iron, ridged roof */}
          <path d={`M ${-h * 0.42} 0 L ${-h * 0.42} ${-h * 0.11} L ${-h * 0.2} ${-h * 0.15} L ${0} ${-h * 0.11} L 0 0 Z`} fill="#8C8276" stroke={steel} strokeWidth={sw} />
          <path d={`M ${-h * 0.45} ${-h * 0.105} L ${-h * 0.2} ${-h * 0.158} L ${h * 0.03} ${-h * 0.105}`} fill="none" stroke="#5A524A" strokeWidth={sw * 2.4} strokeLinejoin="round" />
          {Array.from({length: 14}).map((_, i) => (
            <line key={i} x1={-h * 0.42 + i * h * 0.03} x2={-h * 0.42 + i * h * 0.03} y1={0} y2={-h * 0.1 - (i < 7 ? i : 13 - i) * h * 0.006}
              stroke="rgba(40,36,32,0.35)" strokeWidth={sw * 0.7} />
          ))}
          <rect x={-h * 0.33} y={-h * 0.075} width={h * 0.05} height={h * 0.075} fill="#2A2522" />
          <rect x={-h * 0.14} y={-h * 0.07} width={h * 0.06} height={h * 0.035} fill="#3B342F" />
          <rect x={-h * 0.42} y={-h * 0.11} width={h * 0.42} height={h * 0.11} fill="url(#none)" stroke={rim} strokeWidth={sw * 0.6} opacity={lit} />
        </g>
      )}
      {/* concrete cellar block / substructure */}
      <path d={`M ${-wb * 0.62} 0 L ${-wb * 0.58} ${-h * 0.07} L ${wb * 0.58} ${-h * 0.07} L ${wb * 0.62} 0 Z`} fill="#9E9489" stroke={steel} strokeWidth={sw} />
      <path d={`M ${wb * 0.58} ${-h * 0.07} L ${wb * 0.62} 0`} stroke={rim} strokeWidth={sw * 1.5} />
      <g transform={`translate(0,${-h * 0.07})`}>
        {puffs}
        {/* legs */}
        {[-1, 1].map((s) => (
          <line key={s} x1={lx(0, s as -1 | 1)} y1={0} x2={lx(1, s as -1 | 1)} y2={-h} stroke={steel} strokeWidth={sw * 2.6} strokeLinecap="round" />
        ))}
        <line x1={lx(0, 1)} y1={0} x2={lx(1, 1)} y2={-h} stroke={rim} strokeWidth={sw * 1.1} />
        {girts}
        {/* monkey board and ladder */}
        <rect x={lx(0.68, -1) - h * 0.03} y={ly(0.68) - sw * 2} width={lx(0.68, 1) - lx(0.68, -1) + h * 0.06} height={sw * 3} fill={steel} />
        {Array.from({length: 30}).map((_, i) => (
          <line key={i} x1={lx(i / 30, 1) - h * 0.012} x2={lx(i / 30, 1) - h * 0.026} y1={ly(i / 30)} y2={ly(i / 30)} stroke={steel} strokeWidth={sw * 0.6} />
        ))}
        {/* crown block */}
        <rect x={-wt * 0.85} y={-h - h * 0.03} width={wt * 1.7} height={h * 0.03} fill={steel} />
        <rect x={-wt * 0.4} y={-h - h * 0.055} width={wt * 0.8} height={h * 0.025} fill={steel} />
        <line x1={0} y1={-h} x2={0} y2={-h * 0.18} stroke="#4A4540" strokeWidth={sw * 0.9} />
        {spray}
      </g>
    </g>
  );
};

// ------------------------------------------------------------------ geology cross-section
/** Anticline profile: the Bahrain dome (left) and the Dammam dome (right) along one section line. */
export const domeY = (x: number, a = 1) => -a * (70 * Math.exp(-(((x - 230) / 190) ** 2)) + 64 * Math.exp(-(((x - 850) / 200) ** 2)));
export const layerPath = (top: number, bot: number, a = 1, x0 = -400, x1 = 1480) => {
  const pts = Array.from({length: 61}).map((_, i) => x0 + ((x1 - x0) * i) / 60);
  const up = pts.map((x) => `${x.toFixed(1)} ${(top + domeY(x, a)).toFixed(1)}`);
  const dn = pts.slice().reverse().map((x) => `${x.toFixed(1)} ${(bot + domeY(x, a)).toFixed(1)}`);
  return `M ${up.join(' L ')} L ${dn.join(' L ')} Z`;
};

export type Layer = {top: number; bot: number; fill: string; dots?: string; name?: string};

/** Hatched, dotted sediment layers following the domes. */
export const Strata: React.FC<{layers: Layer[]; id: string}> = ({layers, id}) => (
  <g>
    <defs>
      {layers.map((l, i) => l.dots && (
        <pattern key={i} id={`pt${id}${i}`} width={26} height={18} patternUnits="userSpaceOnUse">
          <circle cx={6} cy={5} r={1.8} fill={l.dots} /><circle cx={19} cy={13} r={1.4} fill={l.dots} />
        </pattern>
      ))}
    </defs>
    {layers.map((l, i) => (
      <g key={i}>
        <path d={layerPath(l.top, l.bot)} fill={l.fill} />
        {l.dots && <path d={layerPath(l.top, l.bot)} fill={`url(#pt${id}${i})`} />}
        <path d={layerPath(l.top, l.top + 2)} fill="rgba(20,16,12,0.45)" />
      </g>
    ))}
  </g>
);

// ------------------------------------------------------------------ 1930s tanker (reference: D.G. Scofield era)
/** Side view, bow to the right: low black hull, red boot-topping, raised forecastle, white midship bridge,
 *  aft engine house with a tall funnel, two masts with booms. Origin: waterline centre; L = length in px. */
export const Tanker1930s: React.FC<{L: number; lit?: number}> = ({L, lit = 0.5}) => {
  const fb = L * 0.055; // freeboard
  return (
    <g>
      <path d={`M ${-L / 2} 0 L ${-L / 2 + L * 0.02} ${-fb} L ${L / 2 - L * 0.06} ${-fb} L ${L / 2 - L * 0.02} ${-fb - L * 0.018} L ${L / 2} ${-fb - L * 0.02} L ${L / 2 - L * 0.03} 0 Z`}
        fill="#1E1C1B" />
      <path d={`M ${-L / 2 + L * 0.004} -${L * 0.006} L ${L / 2 - L * 0.031} -${L * 0.006} L ${L / 2 - L * 0.033} ${L * 0.004} L ${-L / 2 + L * 0.006} ${L * 0.004} Z`} fill="#7E2E1D" />
      <line x1={-L / 2 + L * 0.02} x2={L / 2 - L * 0.06} y1={-fb} y2={-fb} stroke={`rgba(255,210,150,${0.3 + 0.5 * lit})`} strokeWidth={L * 0.002} />
      {/* catwalk */}
      <line x1={-L * 0.33} x2={L * 0.4} y1={-fb - L * 0.018} y2={-fb - L * 0.018} stroke="#2E2A27" strokeWidth={L * 0.003} />
      {/* midship bridge */}
      <rect x={-L * 0.02} y={-fb - L * 0.06} width={L * 0.09} height={L * 0.06} fill="#E8E1D2" />
      <rect x={-L * 0.01} y={-fb - L * 0.075} width={L * 0.07} height={L * 0.016} fill="#D8D0BF" />
      {Array.from({length: 6}).map((_, i) => <rect key={i} x={-L * 0.012 + i * L * 0.012} y={-fb - L * 0.052} width={L * 0.006} height={L * 0.008} fill="#2E3A44" />)}
      {/* aft house and funnel */}
      <rect x={-L * 0.47} y={-fb - L * 0.05} width={L * 0.12} height={L * 0.05} fill="#E3DCCB" />
      <path d={`M ${-L * 0.43} ${-fb - L * 0.05} L ${-L * 0.425} ${-fb - L * 0.12} L ${-L * 0.39} ${-fb - L * 0.12} L ${-L * 0.395} ${-fb - L * 0.05} Z`} fill="#1E1C1B" />
      <rect x={-L * 0.426} y={-fb - L * 0.1} width={L * 0.034} height={L * 0.012} fill="#B0412C" />
      {/* masts and booms */}
      {[L * 0.3, -L * 0.22].map((x, i) => (
        <g key={i}>
          <line x1={x} x2={x} y1={-fb} y2={-fb - L * 0.16} stroke="#2A2725" strokeWidth={L * 0.003} />
          <line x1={x} x2={x + L * 0.07} y1={-fb - L * 0.04} y2={-fb - L * 0.09} stroke="#2A2725" strokeWidth={L * 0.002} />
        </g>
      ))}
      <line x1={L * 0.3} y1={-fb - L * 0.16} x2={-L * 0.22} y2={-fb - L * 0.16} stroke="#2A2725" strokeWidth={L * 0.0012} />
    </g>
  );
};

// ------------------------------------------------------------------ valve wheel and the king's hand (no face)
export const ValveWheel: React.FC<{r: number; rot: number}> = ({r, rot}) => (
  <g>
    <defs>
      <radialGradient id="vwMetal" cx="0.4" cy="0.35" r="0.8">
        <stop offset="0" stopColor="#9C958C" /><stop offset="0.6" stopColor="#4F4A45" /><stop offset="1" stopColor="#2A2725" />
      </radialGradient>
    </defs>
    {/* pipe and flange behind */}
    <rect x={-r * 2.6} y={r * 0.95} width={r * 5.2} height={r * 0.7} rx={r * 0.12} fill="#3D3A36" />
    <rect x={-r * 0.32} y={-r * 0.1} width={r * 0.64} height={r * 1.3} fill="#4A4540" />
    {[-1, 1].map((s) => <rect key={s} x={s * r * 0.9 - r * 0.12} y={r * 0.85} width={r * 0.24} height={r * 0.9} rx={r * 0.05} fill="#57524C" />)}
    <g transform={`rotate(${rot})`}>
      <circle r={r} fill="none" stroke="url(#vwMetal)" strokeWidth={r * 0.17} />
      <circle r={r} fill="none" stroke="rgba(255,220,170,0.35)" strokeWidth={r * 0.03} transform={`translate(${-r * 0.02},${-r * 0.03})`} />
      {[0, 60, 120, 180, 240, 300].map((a) => (
        <line key={a} x1={0} y1={0} x2={r * Math.cos((a * Math.PI) / 180)} y2={r * Math.sin((a * Math.PI) / 180)} stroke="#3F3B37" strokeWidth={r * 0.09} strokeLinecap="round" />
      ))}
      <circle r={r * 0.2} fill="#5E5852" stroke="#2A2725" strokeWidth={r * 0.03} />
    </g>
  </g>
);

/** A hand on a valve rim, from a white thobe sleeve under a dark bisht edged in gold (no face, no likeness). */
export const SleeveHand: React.FC<{s?: number}> = ({s = 1}) => (
  <g transform={`scale(${s})`}>
    <path d="M -420 210 L -120 40 L -70 120 L -360 330 Z" fill="#1E1A17" />
    <path d="M -404 220 L -116 52" stroke="#C9A25E" strokeWidth={9} />
    <path d="M -150 50 L -40 -6 L 0 70 L -100 128 Z" fill="#F1EDE4" />
    <path d="M -146 58 L -36 4" stroke="rgba(150,140,125,0.6)" strokeWidth={4} fill="none" />
    <path d="M -40 -6 C -10 -30 40 -40 74 -30 C 100 -22 104 2 86 10 L 40 22 C 56 30 64 52 46 60 L 0 70 Z" fill="#B98762" stroke="#5E3D27" strokeWidth={4} />
    {[0, 1, 2, 3].map((i) => (
      <path key={i} d={`M ${30 + i * 12} ${-34 + i * 4} q 30 -6 46 14`} stroke="#5E3D27" strokeWidth={4} fill="none" strokeLinecap="round" />
    ))}
  </g>
);

// ------------------------------------------------------------------ the geologist, seen from behind
export const GeologistBack: React.FC<{lean?: number}> = ({lean = 0}) => (
  <g transform={`rotate(${lean})`}>
    {/* shoulders and back, khaki field shirt */}
    <path d="M -230 420 C -230 250 -160 160 -60 140 L 60 140 C 160 160 230 250 230 420 Z" fill="#8A7A56" />
    <path d="M -60 140 L 0 260 L 60 140" fill="none" stroke="#6E6044" strokeWidth={6} />
    <path d="M -200 300 C -150 260 -120 250 -90 250" stroke="#6E6044" strokeWidth={5} fill="none" />
    <path d="M 230 420 C 230 250 160 160 60 140" fill="none" stroke="rgba(255,214,150,0.45)" strokeWidth={6} />
    {/* neck and head from behind, felt field hat */}
    <rect x={-38} y={70} width={76} height={86} rx={30} fill="#A9805E" />
    <ellipse cx={0} cy={40} rx={86} ry={78} fill="#4A3A2C" />
    <ellipse cx={0} cy={24} rx={168} ry={30} fill="#5B4B3A" />
    <path d="M -86 4 C -80 -70 80 -70 86 4 Z" fill="#665441" />
    <path d="M -86 4 L 86 4" stroke="#3B2F23" strokeWidth={10} />
    <ellipse cx={0} cy={24} rx={168} ry={30} fill="none" stroke="rgba(255,214,150,0.35)" strokeWidth={3} />
  </g>
);

// ------------------------------------------------------------------ San Francisco at night through a window
export const BayWindow: React.FC<{x: number; y: number; w: number; h: number; f: number; id: string}> = ({x, y, w, h, f, id}) => (
  <g>
    <defs>
      <linearGradient id={`bay${id}`} x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor="#0E1A2C" /><stop offset="0.62" stopColor="#24365A" /><stop offset="1" stopColor="#0B1320" />
      </linearGradient>
      <clipPath id={`win${id}`}><rect x={x} y={y} width={w} height={h} /></clipPath>
    </defs>
    <g clipPath={`url(#win${id})`}>
      <rect x={x} y={y} width={w} height={h} fill={`url(#bay${id})`} />
      {Array.from({length: 40}).map((_, i) => (
        <circle key={i} cx={x + random(`s${id}${i}`) * w} cy={y + random(`t${id}${i}`) * h * 0.5} r={1.4} fill="#F6EBD0" opacity={0.3 + 0.5 * random(`o${id}${i}`)} />
      ))}
      {/* the bridge (opened 1937): ONE generic silhouette, off-centre so the mullion never splits it into two */}
      <g transform={`translate(${x + w * 0.6},${y + h * 0.66})`}>
        <path d={`M ${-w * 0.7} 0 L ${w * 0.5} 0`} stroke="#B5523A" strokeWidth={5} />
        {[-0.3, 0.14].map((t) => (
          <g key={t} transform={`translate(${w * t},0)`}>
            <rect x={-6} y={-h * 0.3} width={4} height={h * 0.3} fill="#B5523A" />
            <rect x={2} y={-h * 0.3} width={4} height={h * 0.3} fill="#B5523A" />
            {[0.09, 0.19, 0.27].map((k) => <rect key={k} x={-6} y={-h * k} width={12} height={3} fill="#B5523A" />)}
          </g>
        ))}
        <path d={`M ${-w * 0.7} ${-h * 0.06} Q ${-w * 0.5} ${-h * 0.03} ${-w * 0.3} ${-h * 0.3} Q ${-w * 0.08} ${-h * 0.02} ${w * 0.14} ${-h * 0.3} Q ${w * 0.32} ${-h * 0.04} ${w * 0.5} ${-h * 0.05}`}
          fill="none" stroke="#B5523A" strokeWidth={3} />
        {/* the far shore hills under the bridge */}
        <path d={`M ${-w * 0.9} 2 Q ${-w * 0.75} ${-h * 0.1} ${-w * 0.55} 2 Z M ${w * 0.3} 2 Q ${w * 0.45} ${-h * 0.12} ${w * 0.7} 2 Z`} fill="#141E2E" />
      </g>
      <rect x={x} y={y + h * 0.66} width={w} height={h * 0.34} fill="#0A1018" />
      {Array.from({length: 26}).map((_, i) => (
        <rect key={i} x={x + random(`c${id}${i}`) * w} y={y + h * (0.7 + random(`d${id}${i}`) * 0.25)} width={3} height={2}
          fill="#F3C877" opacity={0.4 + 0.4 * Math.sin(f / 20 + i)} />
      ))}
    </g>
    {/* window frame and mullions */}
    <rect x={x} y={y} width={w} height={h} fill="none" stroke="#2A1D14" strokeWidth={22} />
    <line x1={x + w / 2} x2={x + w / 2} y1={y} y2={y + h} stroke="#2A1D14" strokeWidth={14} />
    <line x1={x} x2={x + w} y1={y + h * 0.42} y2={y + h * 0.42} stroke="#2A1D14" strokeWidth={10} />
  </g>
);

// ------------------------------------------------------------------ the geologist's hand drawing on the sheet
/** A right hand in a rolled khaki field-shirt sleeve, holding a pencil; origin = the pencil tip, the forearm leaves
 *  to the lower right. Seen from above, cel-shaded, no face. */
export const DraftingHand: React.FC<{s?: number}> = ({s = 1}) => {
  const ink = '#5E3D27', skin = '#B98762', skinLit = '#CFA17B', skinDark = '#94684A';
  const cap = (x1: number, y1: number, x2: number, y2: number, w: number, fill: string, k: string) => (
    <g key={k}>
      <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={ink} strokeWidth={w + 8} strokeLinecap="round" />
      <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={fill} strokeWidth={w} strokeLinecap="round" />
    </g>
  );
  return (
    <g transform={`scale(${s}) rotate(-55)`}>
      {/* forearm: skin to the rolled cuff, then the khaki sleeve */}
      {cap(70, 70, -40, 300, 104, skin, 'arm')}
      <line x1={78} y1={64} x2={-30} y2={290} stroke={skinLit} strokeWidth={18} strokeLinecap="round" opacity={0.7} />
      <line x1={-40} y1={300} x2={-240} y2={900} stroke="#7C6C4B" strokeWidth={150} />
      <line x1={-12} y1={318} x2={-200} y2={900} stroke="#8F7F5B" strokeWidth={60} opacity={0.6} />
      <g transform="translate(-48,300) rotate(-17)">
        <rect x={-92} y={-34} width={184} height={68} rx={26} fill="#968660" stroke="#5E5236" strokeWidth={5} />
        <line x1={-80} x2={80} y1={0} y2={0} stroke="#6E6044" strokeWidth={4} />
      </g>
      {/* middle finger curled under the pencil */}
      {cap(44, 14, 86, 30, 24, skinDark, 'mid')}
      {/* the pencil */}
      <rect x={26} y={-8} width={176} height={16} fill="#E2B33C" stroke="#7A5A1E" strokeWidth={2} />
      <line x1={30} x2={200} y1={-3} y2={-3} stroke="#F3CF62" strokeWidth={3} />
      <rect x={200} y={-8} width={12} height={16} fill="#B9B2A2" /><rect x={212} y={-8} width={12} height={16} rx={4} fill="#D98C8C" />
      <path d="M 0 0 L 26 -8 L 26 8 Z" fill="#E7CFA3" /><path d="M 0 0 L 8 -2.5 L 8 2.5 Z" fill="#2A2522" />
      {/* back of the hand */}
      <path d="M 52 22 C 50 -14 90 -34 128 -26 C 160 -18 170 24 150 58 C 130 92 84 104 66 86 C 54 74 54 44 52 22 Z" fill={skin} stroke={ink} strokeWidth={4} />
      <path d="M 70 -8 C 96 -26 134 -24 150 -4" stroke={skinLit} strokeWidth={8} fill="none" strokeLinecap="round" opacity={0.8} />
      {[0, 1, 2].map((i) => <path key={i} d={`M ${118 + i * 10} ${-18 + i * 22} q 10 4 14 14`} stroke={skinDark} strokeWidth={4} fill="none" strokeLinecap="round" />)}
      {/* index finger along the pencil, thumb pressing from below */}
      {cap(124, -24, 46, -14, 24, skin, 'idx')}
      <line x1={118} y1={-30} x2={54} y2={-20} stroke={skinLit} strokeWidth={6} strokeLinecap="round" opacity={0.8} />
      {cap(96, 46, 44, 14, 25, skin, 'thb')}
      <ellipse cx={46} cy={-14} rx={8} ry={6} fill="#E3C2A4" opacity={0.8} />
    </g>
  );
};

// ------------------------------------------------------------------ a modern Gulf city rising on the horizon (generic)
/** Towers grow from the horizon one after another (rise 0 -> 1), with lit windows, aviation lights and a road of
 *  moving car lights. Generic: no real building is drawn. */
export const Skyline: React.FC<{horizon: number; rise: number; f: number; id: string}> = ({horizon, rise, f, id}) => {
  const towers = Array.from({length: 30}).map((_, i) => {
    const x = -140 + i * 46 + random(`sx${id}${i}`) * 26;
    const w = 30 + random(`sw${id}${i}`) * 46;
    const tall = i % 6 === 3 ? 1.45 : 1;
    const h = (50 + Math.pow(random(`sh${id}${i}`), 1.5) * 260) * tall;
    const d = random(`sd${id}${i}`) * 0.55;
    return {x, w, h, k: Math.max(0, Math.min(1, (rise - d) / 0.4)), spire: tall > 1 || random(`sp${id}${i}`) > 0.8, shade: i % 3};
  }).sort((a, b) => a.h - b.h);
  return (
    <g>
      <defs>
        <pattern id={`win${id}`} width={11} height={15} patternUnits="userSpaceOnUse">
          <rect x={3} y={4} width={4} height={6} fill="#FFD68A" />
        </pattern>
        <linearGradient id={`hz${id}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#F2B271" stopOpacity={0} /><stop offset="1" stopColor="#F2B271" stopOpacity={0.55} />
        </linearGradient>
      </defs>
      <rect x={-300} y={horizon - 220} width={1680} height={220} fill={`url(#hz${id})`} opacity={rise} />
      {towers.map((t, i) => t.k > 0 && (
        <g key={i}>
          <rect x={t.x} y={horizon - t.h * t.k} width={t.w} height={t.h * t.k} fill={['#121826', '#1A2131', '#161C2A'][t.shade]} />
          <rect x={t.x + t.w - 5} y={horizon - t.h * t.k} width={5} height={t.h * t.k} fill="rgba(242,178,113,0.25)" />
          <rect x={t.x + 4} y={horizon - t.h * t.k + 8} width={Math.max(0, t.w - 10)} height={Math.max(0, t.h * t.k - 10)} fill={`url(#win${id})`}
            opacity={(0.3 + 0.4 * random(`wo${id}${i}`)) * t.k} />
          {t.spire && t.k > 0.95 && (
            <>
              <line x1={t.x + t.w / 2} x2={t.x + t.w / 2} y1={horizon - t.h} y2={horizon - t.h - 34} stroke="#121826" strokeWidth={4} />
              <circle cx={t.x + t.w / 2} cy={horizon - t.h - 36} r={4} fill="#FF5A4A" opacity={0.4 + 0.6 * (Math.sin(f / 6 + i) > 0 ? 1 : 0)} />
            </>
          )}
        </g>
      ))}
      <rect x={-300} y={horizon - 3} width={1680} height={6} fill="#0E121B" opacity={rise} />
      <line x1={-300} x2={1380} y1={horizon} y2={horizon} stroke="#FFC778" strokeWidth={3} strokeDasharray="10 26" strokeDashoffset={-f * 5} opacity={rise} />
      <line x1={-300} x2={1380} y1={horizon + 3} y2={horizon + 3} stroke="#FF6B57" strokeWidth={2} strokeDasharray="8 30" strokeDashoffset={f * 4} opacity={0.8 * rise} />
    </g>
  );
};

export const OIL = {amber: '#D9963F', amberLit: '#F2B95E', crude: '#1A130E', sand: '#C9A77A', sandDark: '#9C7A55', sea: '#1D3B4A', ink: C.ink};
