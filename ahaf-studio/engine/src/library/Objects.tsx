// Reusable props, drawn in the AHAF ink style. All sizes in px; origin = bottom-left unless noted.
import React from 'react';
import {random} from 'remotion';
import {C, FONT, mute} from '../theme';

const ink = C.ink;

/** Shipping container, side view. ft = length in feet, k = px per foot. Origin bottom-left. */
export const Container: React.FC<{
  ft?: number; k?: number; color?: string; kind?: 'steel' | 'aluminum'; label?: string; labelColor?: string; hFt?: number; stroke?: number;
}> = ({ft = 40, k = 10, color = C.rust, kind = 'steel', label, labelColor = '#F3EBDD', hFt, stroke = 4}) => {
  const w = ft * k;
  const h = (hFt ?? (kind === 'aluminum' ? 8 : 8.5)) * k;
  const ribs: React.ReactNode[] = [];
  if (kind === 'steel') {
    for (let x = k * 1.1; x < w - k * 0.9; x += k * 0.75) {
      ribs.push(<line key={x} x1={x} y1={-h + k * 0.5} x2={x} y2={-k * 0.5} stroke="rgba(0,0,0,0.22)" strokeWidth={Math.max(1.5, k * 0.16)} />);
    }
  } else {
    for (let x = w / 7; x < w - 2; x += w / 7) {
      ribs.push(<line key={x} x1={x} y1={-h} x2={x} y2={0} stroke={C.aluminumDark} strokeWidth={Math.max(2, k * 0.25)} />);
      for (let y = -h + k * 0.6; y < -k * 0.3; y += k * 0.9) {
        ribs.push(<circle key={`${x}-${y}`} cx={x} cy={y} r={Math.max(0.8, k * 0.07)} fill={C.aluminumDark} />);
      }
    }
  }
  const cc = k * 0.7;
  return (
    <g>
      <rect x={0} y={-h} width={w} height={h} fill={kind === 'aluminum' ? C.aluminum : color} stroke={ink} strokeWidth={stroke} strokeLinejoin="round" />
      {ribs}
      {kind === 'steel' && [[0, -h], [w - cc, -h], [0, -cc], [w - cc, -cc]].map(([x, y], i) => (
        <rect key={i} x={x} y={y} width={cc} height={cc} fill="rgba(0,0,0,0.35)" />
      ))}
      {label && (
        <text x={w / 2} y={-h / 2} fill={labelColor} fontFamily={FONT.latin} fontWeight={800} fontSize={k * 2.2}
          textAnchor="middle" dominantBaseline="central" letterSpacing={k * 0.25}>{label}</text>
      )}
    </g>
  );
};

export const Sack: React.FC<{s?: number}> = ({s = 1}) => (
  <g transform={`scale(${s})`}>
    <path d="M -34 0 Q -40 -30 -24 -50 L -10 -58 Q 0 -66 10 -58 L 24 -50 Q 40 -30 34 0 Z" fill="#D8C39A" stroke={ink} strokeWidth={5} strokeLinejoin="round" />
    <path d="M -10 -58 Q 0 -50 10 -58" fill="none" stroke={ink} strokeWidth={4} />
    <line x1={-18} y1={-28} x2={18} y2={-28} stroke="rgba(0,0,0,0.25)" strokeWidth={4} />
  </g>
);

export const Barrel: React.FC<{s?: number}> = ({s = 1}) => (
  <g transform={`scale(${s})`}>
    <path d="M -28 0 Q -36 -40 -28 -80 L 28 -80 Q 36 -40 28 0 Z" fill="#9A6A3F" stroke={ink} strokeWidth={5} />
    {[-66, -40, -14].map((y) => <line key={y} x1={-32} y1={y} x2={32} y2={y} stroke={ink} strokeWidth={4} />)}
  </g>
);

export const Crate: React.FC<{s?: number; w?: number; h?: number}> = ({s = 1, w = 70, h = 60}) => (
  <g transform={`scale(${s})`}>
    <rect x={-w / 2} y={-h} width={w} height={h} fill="#C79A5B" stroke={ink} strokeWidth={5} />
    <line x1={-w / 2} y1={-h} x2={w / 2} y2={0} stroke={ink} strokeWidth={4} />
    <line x1={-w / 2} y1={-h / 2} x2={w / 2} y2={-h / 2} stroke={ink} strokeWidth={3} opacity={0.5} />
  </g>
);

export const CottonBale: React.FC<{s?: number}> = ({s = 1}) => (
  <g transform={`scale(${s})`}>
    <rect x={-40} y={-56} width={80} height={56} rx={8} fill={C.cream} stroke={ink} strokeWidth={5} />
    {[-22, 0, 22].map((x) => <line key={x} x1={x} y1={-56} x2={x} y2={0} stroke="#8C7A5A" strokeWidth={4} />)}
  </g>
);

export const ClockFace: React.FC<{r?: number; t: number}> = ({r = 70, t}) => (
  <g>
    <circle r={r} fill="#F7F0E0" stroke={ink} strokeWidth={7} />
    {Array.from({length: 12}).map((_, i) => {
      const a = (i / 12) * Math.PI * 2;
      return <line key={i} x1={Math.sin(a) * r * 0.78} y1={-Math.cos(a) * r * 0.78} x2={Math.sin(a) * r * 0.9} y2={-Math.cos(a) * r * 0.9} stroke={ink} strokeWidth={4} />;
    })}
    <line x1={0} y1={0} x2={Math.sin(t * 0.08) * r * 0.5} y2={-Math.cos(t * 0.08) * r * 0.5} stroke={ink} strokeWidth={7} strokeLinecap="round" />
    <line x1={0} y1={0} x2={Math.sin(t * 0.9) * r * 0.75} y2={-Math.cos(t * 0.9) * r * 0.75} stroke={C.rust} strokeWidth={5} strokeLinecap="round" />
    <circle r={6} fill={ink} />
  </g>
);

/** A sheet of paper with ruled lines; origin = centre. */
export const Paper: React.FC<{w?: number; h?: number; title?: string; lines?: number; rot?: number; fill?: string}> = ({
  w = 300, h = 400, title, lines = 9, rot = 0, fill = '#F8F2E4',
}) => (
  <g transform={`rotate(${rot})`}>
    <rect x={-w / 2 + 8} y={-h / 2 + 10} width={w} height={h} fill="rgba(0,0,0,0.18)" />
    <rect x={-w / 2} y={-h / 2} width={w} height={h} fill={fill} stroke={ink} strokeWidth={5} />
    {title && <text x={0} y={-h / 2 + 56} textAnchor="middle" fontFamily={FONT.latin} fontWeight={800} fontSize={30} letterSpacing={4} fill={ink}>{title}</text>}
    {Array.from({length: lines}).map((_, i) => (
      <line key={i} x1={-w / 2 + 34} x2={w / 2 - 34 - (i % 3) * 30} y1={-h / 2 + 100 + i * ((h - 140) / lines)} y2={-h / 2 + 100 + i * ((h - 140) / lines)}
        stroke="rgba(27,26,23,0.35)" strokeWidth={5} strokeLinecap="round" />
    ))}
  </g>
);

/** Rubber stamp mark; origin = centre. */
export const Stamp: React.FC<{text: string; sub?: string; color?: string; s?: number}> = ({text, sub, color = C.red, s = 1}) => (
  <g transform={`scale(${s}) rotate(-12)`} opacity={0.92}>
    <rect x={-170} y={-58} width={340} height={116} rx={14} fill="none" stroke={color} strokeWidth={9} />
    <text x={0} y={sub ? -6 : 4} textAnchor="middle" dominantBaseline="central" fontFamily={FONT.latin} fontWeight={900} fontSize={36} fill={color} letterSpacing={1}>{text}</text>
    {sub && <text x={0} y={34} textAnchor="middle" dominantBaseline="central" fontFamily={FONT.display} fontWeight={700} fontSize={30} fill={color}>{sub}</text>}
  </g>
);

/** Generic standards seal (text only, not the ISO logo). */
export const Seal: React.FC<{text: string; r?: number}> = ({text, r = 110}) => (
  <g>
    <circle r={r} fill={C.noir2} stroke={C.amber} strokeWidth={8} />
    <circle r={r - 18} fill="none" stroke={C.amber} strokeWidth={3} strokeDasharray="6 8" />
    <text textAnchor="middle" dominantBaseline="central" fontFamily={FONT.latin} fontWeight={900} fontSize={r * 0.6} fill={C.paper} letterSpacing={4}>{text}</text>
  </g>
);

export const Bollard: React.FC = () => (
  <g>
    <rect x={-16} y={-34} width={32} height={34} fill="#3A3A38" stroke={ink} strokeWidth={4} />
    <ellipse cx={0} cy={-36} rx={22} ry={8} fill="#3A3A38" stroke={ink} strokeWidth={4} />
  </g>
);

/** Random-but-stable container colour palette for stacks of modern boxes. */
export const BOX_COLORS = [C.rust, '#2E5E7E', '#3F6B4A', '#C9822B', '#8A8F93', '#6B3E5E', '#B5532E', '#2D4A5A'].map((c) => mute(c));
export const boxColor = (key: string) => BOX_COLORS[Math.floor(random(key) * BOX_COLORS.length)];
