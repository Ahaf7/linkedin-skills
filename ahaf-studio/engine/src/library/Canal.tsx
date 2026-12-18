// Aerial (top-view) assets: ultra-large container ship, the Suez Canal in desert, tugs, dredger, excavator.
// Drawn from documented descriptions (docs/visual-references.md); no logos or company lettering. North is up.
import React, {useMemo} from 'react';
import {random} from 'remotion';
import {C, mute} from '../theme';
import {shade} from './Figure';

const ink = C.ink;

/** Green hull colour of the Ever Given redrawn (a deep green; no company mark or lettering). */
export const EG_GREEN = '#1F6A47';
// muted carrier colours (founder 2026-12-18: bright boxes read as a toy); the documented green hull stays as it is
const BOX_TOP = ['#2F7A55', '#2F7A55', '#2F7A55', '#2A6E4C', '#B5532E', '#2E5E7E', '#8A8F93', '#C9822B', '#6B3E5E', '#D9D4C8', '#3F6B8A', '#7E2E1D'].map((c) => mute(c));

type ShipTopProps = {
  L: number; // length overall in px (bow points to +x, origin = centre)
  beam?: number; // L / beam ratio
  hull?: string;
  seed?: string;
  bridgeAt?: number; // deckhouse centre, fraction of L from the stern
  funnelAt?: number; // engine casing centre, fraction of L from the stern (twin-island layout when != bridgeAt)
  bays?: number;
  rows?: number;
  load?: number; // 0..1 share of stacks loaded
  shadow?: boolean;
  detail?: boolean;
};

/** Container ship seen from above. Twin-island layout (deckhouse forward of midships, funnel aft) as on
 *  today's largest box ships. Origin = centre, bow toward +x. */
export const ShipTop: React.FC<ShipTopProps> = ({
  L, beam = 6.8, hull = EG_GREEN, seed = 'ship', bridgeAt = 0.66, funnelAt = 0.2, bays = 24, rows = 23, load = 1,
  shadow = true, detail = true,
}) => {
  const B = L / beam;
  const h = B / 2;
  const sx = -L / 2;
  const hullD = `M ${sx} ${-h * 0.9} Q ${sx} ${-h} ${sx + L * 0.03} ${-h} L ${L * 0.33} ${-h}
    C ${L * 0.44} ${-h} ${L * 0.49} ${-h * 0.36} ${L / 2} 0 C ${L * 0.49} ${h * 0.36} ${L * 0.44} ${h} ${L * 0.33} ${h}
    L ${sx + L * 0.03} ${h} Q ${sx} ${h} ${sx} ${h * 0.9} Z`;
  const bayW = (L * 0.79) / (bays + 2.2);
  const rowW = (B * 0.9) / rows;
  const x0 = sx + L * 0.065;
  const bridgeX = sx + bridgeAt * L, funnelX = sx + funnelAt * L;
  const cells = useMemo(() => {
    const out: {x: number; y: number; c: string; t: number}[] = [];
    let x = x0;
    for (let b = 0; b < bays; b++) {
      if (Math.abs(x + bayW / 2 - bridgeX) < bayW * 1.1 || Math.abs(x + bayW / 2 - funnelX) < bayW * 0.9) x += bayW * 1.25;
      const taper = x > L * 0.24 ? Math.max(0.55, 1 - ((x - L * 0.24) / (L * 0.12)) * 0.45) : 1;
      const n = Math.round(rows * taper);
      for (let r = 0; r < n; r++) {
        if (random(`${seed}-l-${b}-${r}`) > load) continue;
        const k = random(`${seed}-c-${b}-${r}`);
        out.push({x, y: -((n * rowW) / 2) + r * rowW, c: BOX_TOP[Math.floor(k * BOX_TOP.length)], t: random(`${seed}-t-${b}-${r}`)});
      }
      x += bayW;
    }
    return out;
  }, [L, B, bays, rows, seed, load, bridgeX, funnelX, x0, bayW, rowW]);
  return (
    <g>
      {shadow && <path d={hullD} fill="rgba(20,14,6,0.32)" transform={`translate(${L * 0.012},${B * 0.16})`} />}
      <path d={hullD} fill={hull} stroke={ink} strokeWidth={Math.max(2, L * 0.004)} strokeLinejoin="round" />
      <path d={hullD} fill="#5B6266" transform={`scale(0.965,0.86)`} />
      {/* container stacks: lighter tops = higher stacks */}
      {cells.map((c, i) => (
        <rect key={i} x={c.x} y={c.y} width={bayW * 0.94} height={rowW * 0.92}
          fill={shade(c.c, 0.82 + c.t * 0.3)} />
      ))}
      {detail && cells.length > 0 && Array.from({length: bays}).map((_, b) => (
        <line key={b} x1={x0 + b * bayW} x2={x0 + b * bayW} y1={-h * 0.88} y2={h * 0.88} stroke="rgba(0,0,0,0.18)" strokeWidth={Math.max(0.6, L * 0.0012)} />
      ))}
      {/* forecastle with breakwater */}
      <path d={`M ${L * 0.36} ${-h * 0.86} L ${L * 0.40} 0 L ${L * 0.36} ${h * 0.86}`} fill="none" stroke="#E9E4D8" strokeWidth={Math.max(1.5, L * 0.004)} />
      {detail && [[0.43, -0.25], [0.43, 0.25], [-0.47, -0.5], [-0.47, 0.5]].map(([a, b], i) => (
        <circle key={i} cx={L * a} cy={h * b} r={B * 0.05} fill="#8E979D" stroke={ink} strokeWidth={Math.max(0.8, L * 0.0015)} />
      ))}
      {/* engine casing and funnel (aft island) */}
      <rect x={funnelX - L * 0.014} y={-h * 0.55} width={L * 0.028} height={B * 0.55} fill={shade(hull, 0.8)} stroke={ink} strokeWidth={Math.max(1, L * 0.002)} />
      <ellipse cx={funnelX} cy={-h * 0.12} rx={L * 0.006} ry={B * 0.06} fill="#151515" />
      <ellipse cx={funnelX} cy={h * 0.12} rx={L * 0.006} ry={B * 0.06} fill="#151515" />
      {/* deckhouse with bridge wings spanning the beam (forward island) */}
      <rect x={bridgeX - L * 0.004} y={-h * 1.04} width={L * 0.012} height={B * 1.08} fill="#F2EEE4" stroke={ink} strokeWidth={Math.max(1, L * 0.002)} />
      <rect x={bridgeX - L * 0.02} y={-h * 0.5} width={L * 0.034} height={B * 0.5} fill="#F7F4EC" stroke={ink} strokeWidth={Math.max(1, L * 0.002)} />
      {detail && <circle cx={bridgeX} cy={0} r={B * 0.06} fill="none" stroke="#9AA4AA" strokeWidth={Math.max(1, L * 0.002)} />}
    </g>
  );
};

/** The Ever Given redrawn from documented traits: ~400 m x 59 m (ratio 6.8), deep green hull, mixed boxes. */
export const EverGivenTop: React.FC<{L: number; seed?: string; shadow?: boolean}> = ({L, seed = 'eg', shadow}) => (
  <ShipTop L={L} beam={6.8} hull={EG_GREEN} seed={seed} shadow={shadow} />
);

/** Harbour tug from above: rounded hull, fender ring, white wheelhouse. Bow toward +x. */
export const TugTop: React.FC<{L?: number; hull?: string}> = ({L = 60, hull = '#B5532E'}) => {
  const B = L * 0.42;
  const d = `M ${-L / 2} ${-B / 2} L ${L * 0.18} ${-B / 2} Q ${L / 2} ${-B / 2} ${L / 2} 0 Q ${L / 2} ${B / 2} ${L * 0.18} ${B / 2} L ${-L / 2} ${B / 2} Z`;
  return (
    <g>
      <path d={d} fill="rgba(20,14,6,0.3)" transform={`translate(${L * 0.06},${L * 0.08})`} />
      <path d={d} fill="#222" />
      <path d={d} fill={hull} stroke={ink} strokeWidth={L * 0.03} transform="scale(0.9)" />
      <rect x={-L * 0.12} y={-B * 0.28} width={L * 0.3} height={B * 0.56} rx={L * 0.04} fill="#F2EEE4" stroke={ink} strokeWidth={L * 0.025} />
      <rect x={-L * 0.42} y={-B * 0.12} width={L * 0.16} height={B * 0.24} fill="#6E6A60" />
    </g>
  );
};

/** Cutter-suction dredger from above: pontoon, cutter ladder (toward +x), spuds and a floating pipeline (to -x). */
export const DredgerTop: React.FC<{L?: number; cut?: number}> = ({L = 120, cut = 0}) => {
  const B = L * 0.3;
  return (
    <g>
      <rect x={-L * 0.45 + L * 0.04} y={-B / 2 + L * 0.05} width={L * 0.8} height={B} fill="rgba(20,14,6,0.3)" />
      <rect x={-L * 0.45} y={-B / 2} width={L * 0.8} height={B} fill="#D7A32E" stroke={ink} strokeWidth={L * 0.015} />
      <rect x={-L * 0.2} y={-B * 0.3} width={L * 0.26} height={B * 0.6} fill="#F2EEE4" stroke={ink} strokeWidth={L * 0.012} />
      <rect x={L * 0.3} y={-B * 0.09} width={L * 0.36} height={B * 0.18} fill="#8E979D" stroke={ink} strokeWidth={L * 0.012} />
      <g transform={`translate(${L * 0.68},0) rotate(${cut * 360})`}>
        <circle r={B * 0.2} fill="#6E6A60" stroke={ink} strokeWidth={L * 0.012} />
        {[0, 60, 120].map((a) => <line key={a} x1={-B * 0.2} x2={B * 0.2} transform={`rotate(${a})`} stroke={ink} strokeWidth={L * 0.01} />)}
      </g>
      <circle cx={-L * 0.42} cy={-B * 0.32} r={B * 0.09} fill="#3B3B3B" />
      <circle cx={-L * 0.42} cy={B * 0.32} r={B * 0.09} fill="#3B3B3B" />
      {Array.from({length: 9}).map((_, i) => (
        <circle key={i} cx={-L * 0.5 - i * L * 0.09} cy={Math.sin(i * 0.7) * B * 0.25} r={B * 0.1} fill="#E0A43A" stroke={ink} strokeWidth={L * 0.008} />
      ))}
    </g>
  );
};

/** Hydraulic excavator from above: tracks, yellow body, cab and a boom that swings (swing in degrees). */
export const ExcavatorTop: React.FC<{L?: number; swing?: number; reach?: number}> = ({L = 30, swing = 0, reach = 1}) => (
  <g>
    <rect x={-L * 0.42} y={-L * 0.36} width={L * 0.84} height={L * 0.18} rx={L * 0.05} fill="#2A2A28" />
    <rect x={-L * 0.42} y={L * 0.18} width={L * 0.84} height={L * 0.18} rx={L * 0.05} fill="#2A2A28" />
    <g transform={`rotate(${swing})`}>
      <rect x={-L * 0.34} y={-L * 0.28} width={L * 0.6} height={L * 0.56} rx={L * 0.06} fill="#E7B428" stroke={ink} strokeWidth={L * 0.04} />
      <rect x={-L * 0.02} y={-L * 0.26} width={L * 0.22} height={L * 0.22} fill="#3E4A52" stroke={ink} strokeWidth={L * 0.03} />
      <rect x={L * 0.2} y={-L * 0.07} width={L * 0.62 * reach} height={L * 0.14} fill="#E7B428" stroke={ink} strokeWidth={L * 0.035} />
      <rect x={L * 0.18 + L * 0.62 * reach} y={-L * 0.13} width={L * 0.14} height={L * 0.26} rx={L * 0.03} fill="#5B5B55" stroke={ink} strokeWidth={L * 0.03} />
    </g>
  </g>
);

/** Suez Canal, top view, north up: desert banks, water channel of width w centred on x = cx, a bank road (west).
 *  Drawn tall (y from -3000 to 5000) so cameras can travel; dug = sand removed around the bow (0..1). */
export const CanalTop: React.FC<{cx?: number; w: number; f: number; id: string; dug?: {x: number; y: number; r: number; k: number}}> = ({
  cx = 540, w, f, id, dug,
}) => {
  const dunes = useMemo(() => Array.from({length: 120}).map((_, i) => ({
    x: random(`${id}dx${i}`) * 4200 - 1600, y: random(`${id}dy${i}`) * 8000 - 3000,
    rx: 60 + random(`${id}dr${i}`) * 260, ry: 20 + random(`${id}dq${i}`) * 70, a: random(`${id}da${i}`) * 50 - 25,
    l: random(`${id}dl${i}`) > 0.5,
  })), [id]);
  const x0 = cx - w / 2, x1 = cx + w / 2;
  const slope = w * 0.11;
  return (
    <g>
      <defs>
        <linearGradient id={`${id}-water`} x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="#3C8197" />
          <stop offset="0.5" stopColor="#24607A" />
          <stop offset="1" stopColor="#3C8197" />
        </linearGradient>
      </defs>
      <rect x={-2000} y={-3200} width={5200} height={8600} fill="#D9BE8C" />
      {dunes.map((d, i) => (d.x < x0 - slope - d.rx * 0.5 || d.x > x1 + slope + d.rx * 0.5) && (
        <ellipse key={i} cx={d.x} cy={d.y} rx={d.rx} ry={d.ry} transform={`rotate(${d.a} ${d.x} ${d.y})`}
          fill={d.l ? 'rgba(244,226,186,0.35)' : 'rgba(150,112,62,0.16)'} />
      ))}
      {/* west bank road and track on the east bank */}
      <rect x={x0 - slope - 210} y={-3200} width={46} height={8600} fill="#5E5A52" />
      <line x1={x0 - slope - 187} x2={x0 - slope - 187} y1={-3200} y2={5400} stroke="#E9E1CC" strokeWidth={3} strokeDasharray="30 30" />
      <rect x={x1 + slope + 160} y={-3200} width={26} height={8600} fill="rgba(140,110,70,0.35)" />
      {/* banks: wet slope, then water */}
      <rect x={x0 - slope} y={-3200} width={w + slope * 2} height={8600} fill="#BFA676" />
      <rect x={x0 - slope * 0.35} y={-3200} width={w + slope * 0.7} height={8600} fill="#9C9A82" />
      <rect x={x0} y={-3200} width={w} height={8600} fill={`url(#${id}-water)`} />
      {Array.from({length: 26}).map((_, i) => {
        const y = ((i * 337 + f * 1.4) % 8400) - 3100;
        return <line key={i} x1={x0 + 30 + (i % 5) * w * 0.17} x2={x0 + 90 + (i % 5) * w * 0.17} y1={y} y2={y}
          stroke="rgba(255,255,255,0.16)" strokeWidth={3} strokeLinecap="round" />;
      })}
      {/* sand dug out around the bow (dredging/excavation) */}
      {dug && dug.k > 0 && (
        <ellipse cx={dug.x} cy={dug.y} rx={dug.r * dug.k} ry={dug.r * 0.7 * dug.k} fill="#3C8197" opacity={0.85} />
      )}
    </g>
  );
};

/** Blowing dust: translucent streaks drifting with the wind (direction deg, 0 = toward +x). */
export const Dust: React.FC<{f: number; o: number; dir?: number; id: string}> = ({f, o, dir = 200, id}) => {
  if (o <= 0) return null;
  const a = (dir * Math.PI) / 180;
  return (
    <g opacity={o}>
      <rect x={-2000} y={-3000} width={5000} height={8000} fill="rgba(214,182,128,0.22)" />
      {Array.from({length: 70}).map((_, i) => {
        const sp = 18 + random(`${id}s${i}`) * 22;
        const x = ((random(`${id}x${i}`) * 1600 + Math.cos(a) * f * sp) % 1600 + 1600) % 1600 - 260;
        const y = ((random(`${id}y${i}`) * 2400 + Math.sin(a) * f * sp) % 2400 + 2400) % 2400 - 240;
        const len = 80 + random(`${id}l${i}`) * 220;
        return <line key={i} x1={x} y1={y} x2={x - Math.cos(a) * len} y2={y - Math.sin(a) * len}
          stroke="rgba(236,214,170,0.5)" strokeWidth={3 + random(`${id}w${i}`) * 6} strokeLinecap="round" />;
      })}
    </g>
  );
};
