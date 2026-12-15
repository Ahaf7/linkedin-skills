// Harbor sets for period scenes (1930s–1950s piers): sky with distant port, riveted hull wall, timber pier.
// Generic period architecture, not a specific landmark. All in 1080x1920 SVG coordinates.
import React from 'react';
import {C} from '../theme';
import {shade} from './Figure';

export type Mood = 'day' | 'dusk' | 'evening';
const SKY: Record<Mood, [string, string, string, string]> = {
  day: ['#5E7183', '#9FB0B9', '#D8D3C3', '#EADFC8'],
  dusk: ['#262A36', '#5D4E58', '#B9806A', '#E7B57C'],
  evening: ['#161A24', '#2E3140', '#6A5560', '#A8786A'],
};

/** Sky, low sun glow, hazy distant port (warehouses, derricks, a few towers) down to the horizon y. */
export const HarborSky: React.FC<{horizon: number; mood?: Mood; pan?: number; id: string}> = ({horizon, mood = 'dusk', pan = 0, id}) => {
  const [c0, c1, c2, c3] = SKY[mood];
  const far = mood === 'day' ? '#7D8790' : mood === 'dusk' ? '#4A4250' : '#2A2B36';
  const near = shade(far, 0.78);
  return (
    <g>
      <defs>
        <linearGradient id={`sky${id}`} x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor={c0} /><stop offset="0.45" stopColor={c1} /><stop offset="0.8" stopColor={c2} /><stop offset="1" stopColor={c3} />
        </linearGradient>
        <radialGradient id={`sun${id}`} cx="0.5" cy="0.5" r="0.5">
          <stop offset="0" stopColor="#FFE3A8" stopOpacity={mood === 'evening' ? 0.35 : 0.8} /><stop offset="1" stopColor="#FFE3A8" stopOpacity={0} />
        </radialGradient>
      </defs>
      <rect x={-600} y={-600} width={2400} height={horizon + 600} fill={`url(#sky${id})`} />
      <ellipse cx={260 + pan * 0.2} cy={horizon - 60} rx={520} ry={260} fill={`url(#sun${id})`} />
      {/* far skyline */}
      <g transform={`translate(${pan * 0.25},0)`} fill={far} opacity={0.75}>
        {[[-200, 70], [-120, 150], [-60, 95], [40, 210], [110, 130], [190, 260], [260, 150], [360, 110], [430, 190], [520, 90], [610, 140],
          [700, 230], [780, 120], [880, 170], [980, 100], [1060, 200], [1150, 120]].map(([x, h], i) => (
          <rect key={i} x={x} y={horizon - h} width={i % 3 === 0 ? 70 : 86} height={h} />
        ))}
        <rect x={190 + 30} y={horizon - 300} width={14} height={50} />
        <rect x={700 + 34} y={horizon - 270} width={12} height={44} />
      </g>
      {/* nearer warehouses and derricks */}
      <g transform={`translate(${pan * 0.5},0)`} fill={near}>
        <path d={`M -300 ${horizon} L -300 ${horizon - 70} L -120 ${horizon - 110} L 60 ${horizon - 70} L 60 ${horizon} Z`} />
        <path d={`M 120 ${horizon} L 120 ${horizon - 60} L 420 ${horizon - 60} L 420 ${horizon} Z`} />
        {[160, 220, 280, 340].map((x) => <rect key={x} x={x} y={horizon - 46} width={30} height={22} fill={shade('#E8B46A', mood === 'day' ? 0.6 : 1)} opacity={mood === 'day' ? 0.2 : 0.55} />)}
        <g stroke={near} strokeWidth={6} fill="none">
          <path d={`M 470 ${horizon} L 470 ${horizon - 190} L 600 ${horizon - 120} M 470 ${horizon - 190} L 430 ${horizon - 40}`} />
          <path d={`M 900 ${horizon} L 900 ${horizon - 170} L 1010 ${horizon - 110} M 900 ${horizon - 170} L 860 ${horizon - 30}`} />
        </g>
      </g>
      <rect x={-600} y={horizon - 30} width={2400} height={60} fill={c3} opacity={0.35} />
    </g>
  );
};

/** Riveted ship's side: steel plates, seams, rivets, portholes, rust streaks, deck rail on top. */
export const HullWall: React.FC<{x: number; y: number; w: number; h: number; color?: string; ports?: number[]}> = ({
  x, y, w, h, color = '#3A3F44', ports = [0.32, 0.7],
}) => {
  const rows = Math.max(3, Math.round(h / 120));
  const cols = Math.max(3, Math.round(w / 150));
  return (
    <g>
      <rect x={x} y={y} width={w} height={h} fill={color} stroke={C.ink} strokeWidth={6} />
      {/* light falls from the left: lighter upper plates, darker toward the waterline */}
      <rect x={x} y={y} width={w} height={h} fill="url(#hullShade)" />
      <defs>
        <linearGradient id="hullShade" x1="0" x2="0" y1="0" y2="1">
          <stop offset="0" stopColor="#FFFFFF" stopOpacity={0.08} /><stop offset="1" stopColor="#000" stopOpacity={0.28} />
        </linearGradient>
      </defs>
      {Array.from({length: rows - 1}).map((_, r) => {
        const yy = y + ((r + 1) * h) / rows;
        return (
          <g key={'r' + r}>
            <line x1={x} x2={x + w} y1={yy} y2={yy} stroke="rgba(0,0,0,0.45)" strokeWidth={4} />
            <line x1={x} x2={x + w} y1={yy + 3} y2={yy + 3} stroke="rgba(255,255,255,0.07)" strokeWidth={2} />
            {Array.from({length: Math.floor(w / 26)}).map((__, k) => <circle key={k} cx={x + 13 + k * 26} cy={yy - 9} r={2.6} fill="rgba(0,0,0,0.35)" />)}
          </g>
        );
      })}
      {Array.from({length: cols - 1}).map((_, c) => {
        const xx = x + ((c + 1) * w) / cols + (c % 2 ? 30 : -20);
        return <line key={'c' + c} x1={xx} x2={xx} y1={y} y2={y + h} stroke="rgba(0,0,0,0.3)" strokeWidth={3} />;
      })}
      {ports.map((t, i) => (
        <g key={'p' + i}>
          <circle cx={x + w * t} cy={y + h * 0.18} r={22} fill="#1B2027" stroke="#8C9298" strokeWidth={6} />
          <circle cx={x + w * t - 6} cy={y + h * 0.18 - 6} r={6} fill="rgba(255,255,255,0.18)" />
          <path d={`M ${x + w * t - 4} ${y + h * 0.18 + 26} q 4 60 -2 ${h * 0.35}`} stroke={C.rustDark} strokeWidth={7} opacity={0.4} fill="none" />
        </g>
      ))}
      {[0.12, 0.55, 0.86].map((t) => (
        <path key={t} d={`M ${x + w * t} ${y + h * 0.42} q 6 80 0 ${h * 0.4}`} stroke={C.rust} strokeWidth={5} opacity={0.25} fill="none" />
      ))}
      {/* deck edge and rail */}
      <rect x={x - 10} y={y - 12} width={w + 20} height={16} fill={shade(color, 0.7)} stroke={C.ink} strokeWidth={5} />
      <g stroke={C.ink} strokeWidth={4}>
        <line x1={x - 10} x2={x + w + 10} y1={y - 62} y2={y - 62} />
        {Array.from({length: Math.floor(w / 70) + 1}).map((_, i) => <line key={i} x1={x - 6 + i * 70} x2={x - 6 + i * 70} y1={y - 62} y2={y - 12} />)}
      </g>
    </g>
  );
};

/** Timber pier from y down: planks with joints and nail heads, a stone/steel edge, an iron bollard. */
export const Pier: React.FC<{x: number; y: number; w: number; h?: number; color?: string; bollard?: number}> = ({
  x, y, w, h = 800, color = '#8C6A47', bollard,
}) => (
  <g>
    <rect x={x} y={y} width={w} height={h} fill={color} />
    <defs>
      <linearGradient id="pierShade" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor="#000" stopOpacity={0.05} /><stop offset="1" stopColor="#000" stopOpacity={0.35} />
      </linearGradient>
    </defs>
    {Array.from({length: Math.ceil(h / 64)}).map((_, i) => {
      const yy = y + 22 + i * 64;
      return (
        <g key={i}>
          <line x1={x} x2={x + w} y1={yy} y2={yy} stroke="rgba(0,0,0,0.32)" strokeWidth={4} />
          {Array.from({length: Math.ceil(w / 260) + 1}).map((__, k) => {
            const jx = x + ((k * 260 + (i % 3) * 90) % (w + 260)) - 60;
            return (
              <g key={k}>
                <line x1={jx} x2={jx} y1={yy} y2={yy + 64} stroke="rgba(0,0,0,0.28)" strokeWidth={3} />
                <circle cx={jx + 10} cy={yy + 14} r={2.4} fill="rgba(0,0,0,0.4)" /><circle cx={jx - 10} cy={yy + 14} r={2.4} fill="rgba(0,0,0,0.4)" />
              </g>
            );
          })}
        </g>
      );
    })}
    <rect x={x} y={y} width={w} height={h} fill="url(#pierShade)" />
    <rect x={x} y={y - 6} width={w} height={16} fill={shade(color, 0.72)} stroke={C.ink} strokeWidth={5} />
    {bollard !== undefined && (
      <g transform={`translate(${bollard},${y + 6})`}>
        <path d="M -26 0 L -22 -54 Q -30 -60 -26 -70 L 26 -70 Q 30 -60 22 -54 L 26 0 Z" fill="#2B2C2E" stroke={C.ink} strokeWidth={5} strokeLinejoin="round" />
        <rect x={-30} y={-76} width={60} height={10} rx={4} fill="#3A3B3E" stroke={C.ink} strokeWidth={4} />
        <path d="M -40 -30 q 40 18 80 0" stroke="#B49A6E" strokeWidth={9} fill="none" strokeLinecap="round" />
      </g>
    )}
  </g>
);

/** Soft pool of light (studio / spotlight) to separate figures from a dark background. */
export const Spotlight: React.FC<{cx: number; cy: number; rx: number; ry: number; color?: string; opacity?: number; id: string}> = ({
  cx, cy, rx, ry, color = '#E8C98A', opacity = 0.22, id,
}) => (
  <g>
    <defs>
      <radialGradient id={`spot${id}`} cx="0.5" cy="0.5" r="0.5">
        <stop offset="0" stopColor={color} stopOpacity={opacity} /><stop offset="1" stopColor={color} stopOpacity={0} />
      </radialGradient>
    </defs>
    <ellipse cx={cx} cy={cy} rx={rx} ry={ry} fill={`url(#spot${id})`} />
  </g>
);
