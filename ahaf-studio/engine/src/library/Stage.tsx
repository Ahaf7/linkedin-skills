// Stage pieces: camera, backgrounds, water, documentary typography, captions, watermark.
import React from 'react';
import {AbsoluteFill, Img, random, staticFile, useCurrentFrame} from 'remotion';
import {BAND, BAND2, C, FONT, SAFE} from '../theme';
import {fadeIn, tw} from '../lib/anim';

export const W = 1080, H = 1920;

/** Camera: zoom/pan around a focus point, values already resolved for this frame. */
export const Camera: React.FC<{zoom?: number; x?: number; y?: number; rot?: number; children: React.ReactNode}> = ({
  zoom = 1, x = 0, y = 0, rot = 0, children,
}) => (
  <AbsoluteFill style={{transformOrigin: '50% 50%', scale: String(zoom), translate: `${x}px ${y}px`, rotate: `${rot}deg`}}>
    {children}
  </AbsoluteFill>
);

/** Full-frame SVG layer in 1080x1920 coordinates. */
export const Svg: React.FC<{children: React.ReactNode; style?: React.CSSProperties}> = ({children, style}) => (
  <svg viewBox={`0 0 ${W} ${H}`} width={W} height={H} style={{position: 'absolute', inset: 0, overflow: 'visible', ...style}}>
    {children}
  </svg>
);

export const Texture: React.FC<{name: 'paper' | 'grain'; opacity?: number; blend?: React.CSSProperties['mixBlendMode']}> = ({
  name, opacity = 1, blend = 'multiply',
}) => (
  <AbsoluteFill style={{pointerEvents: 'none'}}>
    <Img src={staticFile(`textures/${name}.png`)} style={{width: W, height: H, opacity, mixBlendMode: blend}} />
  </AbsoluteFill>
);

export const PaperBg: React.FC<{color?: string}> = ({color = C.paper}) => (
  <AbsoluteFill style={{background: color}}>
    <Texture name="paper" opacity={0.9} />
  </AbsoluteFill>
);

export const NoirBg: React.FC<{grid?: boolean}> = ({grid = true}) => (
  <AbsoluteFill style={{background: `radial-gradient(120% 80% at 50% 35%, ${C.noir2} 0%, ${C.noir} 70%)`}}>
    {grid && (
      <Svg>
        {Array.from({length: 13}).map((_, i) => <line key={'v' + i} x1={i * 90} x2={i * 90} y1={0} y2={H} stroke="rgba(197,137,83,0.045)" strokeWidth={2} />)}
        {Array.from({length: 22}).map((_, i) => <line key={'h' + i} y1={i * 90} y2={i * 90} x1={0} x2={W} stroke="rgba(197,137,83,0.045)" strokeWidth={2} />)}
      </Svg>
    )}
    <Texture name="grain" opacity={0.5} blend="screen" />
  </AbsoluteFill>
);

export const BlueprintBg: React.FC = () => (
  <AbsoluteFill style={{background: C.blueprint}}>
    <Svg>
      {Array.from({length: 28}).map((_, i) => <line key={'v' + i} x1={i * 40} x2={i * 40} y1={0} y2={H} stroke="rgba(255,255,255,0.08)" strokeWidth={i % 5 === 0 ? 3 : 1.5} />)}
      {Array.from({length: 49}).map((_, i) => <line key={'h' + i} y1={i * 40} y2={i * 40} x1={0} x2={W} stroke="rgba(255,255,255,0.08)" strokeWidth={i % 5 === 0 ? 3 : 1.5} />)}
    </Svg>
    <Texture name="grain" opacity={0.35} blend="screen" />
  </AbsoluteFill>
);

/** Dusk sky with a low sun; origin of the horizon at y. */
export const DuskSky: React.FC<{horizon?: number; sun?: boolean}> = ({horizon = 1100, sun = true}) => (
  <AbsoluteFill style={{background: `linear-gradient(180deg, ${C.sky3} 0%, #7A4A58 ${horizon * 0.035}%, ${C.sky2} ${horizon * 0.06}%, ${C.sky1} ${(horizon / H) * 100}%)`}}>
    {sun && (
      <Svg><circle cx={760} cy={horizon - 40} r={110} fill="#FBDDA0" opacity={0.85} /></Svg>
    )}
  </AbsoluteFill>
);

/** Animated sea from y down: flat colour + drifting hand-drawn wave strokes. */
export const Sea: React.FC<{y: number; color?: string; deep?: string; f: number; speed?: number}> = ({y, color = C.sea, deep = C.seaDeep, f, speed = 1}) => (
  <g>
    <rect x={-400} y={y} width={W + 800} height={H - y + 600} fill={`url(#seaGrad)`} />
    <defs>
      <linearGradient id="seaGrad" x1="0" x2="0" y1="0" y2="1">
        <stop offset="0" stopColor={color} /><stop offset="1" stopColor={deep} />
      </linearGradient>
    </defs>
    {Array.from({length: 14}).map((_, i) => {
      const yy = y + 18 + i * i * 9;
      const off = ((f * speed * (1 + i * 0.15)) % 160) - 160;
      return (
        <path key={i} d={Array.from({length: 12}).map((__, k) => `M ${off + k * 160 - 200} ${yy} q 20 -8 40 0`).join(' ')}
          stroke="rgba(255,255,255,0.28)" strokeWidth={3 + i * 0.3} fill="none" strokeLinecap="round" />
      );
    })}
  </g>
);

/** Documentary label: Arabic or Latin text on a small ink card. */
export const Label: React.FC<{text: string; x: number; y: number; size?: number; latin?: boolean; color?: string; bg?: string; f: number; at?: number; anchor?: 'center' | 'right' | 'left'}> = ({
  text, x, y, size = 46, latin, color = C.paper, bg = 'rgba(14,22,32,0.86)', f, at = 0, anchor = 'center',
}) => {
  const o = fadeIn(f, at, 8);
  const tx = anchor === 'center' ? '-50%' : anchor === 'right' ? '-100%' : '0%';
  return (
    <div style={{
      position: 'absolute', left: x, top: y, translate: `${tx} ${tw(f, [at, at + 10], [14, 0])}px`, opacity: o,
      background: bg, color, padding: `${size * 0.22}px ${size * 0.5}px`, borderRadius: 10,
      fontFamily: latin ? FONT.latin : FONT.display, fontWeight: latin ? 800 : 700, fontSize: size, whiteSpace: 'nowrap',
      direction: latin ? 'ltr' : 'rtl', letterSpacing: latin ? 2 : 0, borderBottom: `5px solid ${C.amber}`,
    }}>{text}</div>
  );
};

/** Big date stamp used for turning points (e.g. 26 April 1956). */
export const DateStamp: React.FC<{day: string; year: string; x: number; y: number; f: number; at?: number}> = ({day, year, x, y, f, at = 0}) => (
  <div style={{position: 'absolute', left: x, top: y, translate: '-50% 0', opacity: fadeIn(f, at, 6), textAlign: 'center',
    scale: String(tw(f, [at, at + 8], [1.25, 1]))}}>
    <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 54, color: C.paper, direction: 'rtl'}}>{day}</div>
    <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 150, color: C.amber, lineHeight: 1, letterSpacing: 6}}>{year}</div>
  </div>
);

export type Cue = {text: string; start: number; end: number}; // frames, relative to the scene

/** Latin runs (names said in English) set in Inter, like every other Latin label: Noto Naskh's own Latin is a serif. */
const latinRuns = (t: string) => t.split(/([A-Za-z][A-Za-z.'\- ]*[A-Za-z.])/).map((part, i) => (i % 2 ? (
  <span key={i} style={{fontFamily: FONT.latin, fontWeight: 700, fontSize: '0.9em', direction: 'ltr', unicodeBidi: 'isolate'}}>{part}</span>
) : part));

/** Key words of a line in aged gold (type v2: one per line, sparingly). */
const goldRuns = (t: string, gold: string[]) => {
  const hit = gold.find((g) => g && t.includes(g));
  if (!hit) return latinRuns(t);
  const [a, ...rest] = t.split(hit);
  return [...latinRuns(a), <span key="gold" style={{color: C.gold}}>{hit}</span>, ...latinRuns(rest.join(hit))];
};

/** Arabic subtitles, one phrase at a time, inside the Shorts safe area. `look` (project.json caption_style):
 * 'band' (hybrid directive: dark band, Almarai), 'outline' (thin dark edge, no band), 'v2' (founder's type decision
 * 2026-12-18 on trial: El Messiri SemiBold in a slimmer band, warm ivory, soft shadow, gold key words). */
export const Captions: React.FC<{cues: Cue[]; y?: number; tone?: 'light' | 'dark' | ('light' | 'dark')[];
  look?: 'band' | 'outline' | 'v2'; gold?: string[]}> = ({cues, y = 1265, tone = 'light', look = 'band', gold = []}) => {
  const f = useCurrentFrame();
  const cur = cues.find((c) => f >= c.start - 2 && f < c.end + 6);
  if (!cur) return null;
  void tone;
  const o = Math.min(fadeIn(f, cur.start - 2, 4), 1 - tw(f, [cur.end + 2, cur.end + 6], [0, 1]));
  if (look === 'v2') {
    return (
      <div style={{position: 'absolute', left: SAFE.left, right: SAFE.right, top: y, display: 'flex', justifyContent: 'center', opacity: o}}>
        <div style={{...BAND2, direction: 'rtl', textAlign: 'center', fontSize: 58, lineHeight: 1.36, padding: '3px 26px 9px',
          maxWidth: 900, textWrap: 'balance'} as React.CSSProperties}>{goldRuns(cur.text, gold)}</div>
      </div>
    );
  }
  return (
    <div style={{position: 'absolute', left: SAFE.left, right: SAFE.right, top: y, display: 'flex', justifyContent: 'center', opacity: o}}>
      <div style={{
        // hybrid directive (2026-12-18): always in the dark band, ivory ink; `tone` is kept for old project files only
        // `outline` (project.json caption_style): ivory letters with a thin dark edge painted under the fill, no band
        ...(look === 'outline' ? {color: C.ivory, WebkitTextStroke: '9px rgba(20,17,14,0.92)', paintOrder: 'stroke fill'} : BAND),
        direction: 'rtl', textAlign: 'center', fontFamily: FONT.arabic, fontWeight: 800, fontSize: 60, lineHeight: 1.45,
        padding: '8px 34px 14px', maxWidth: 900,
        textWrap: 'balance',
      } as React.CSSProperties}>{latinRuns(cur.text)}</div>
    </div>
  );
};

/** NFQ watermark, top-left inside the safe area: the official emblem, small and unaltered, beside NFQ in bronze-gold.
 * Without the git-ignored logo file it falls back to the lettering alone. */
export const Watermark: React.FC<{dark?: boolean; logo?: string}> = ({dark, logo}) => (
  <div style={{position: 'absolute', left: SAFE.left, top: 86, display: 'flex', alignItems: 'center', gap: 12,
    opacity: dark ? 0.72 : 0.88}}>
    {logo && <Img src={staticFile(logo)} style={{width: 56, height: 56, borderRadius: '50%',
      boxShadow: '0 0 0 2px rgba(197,137,83,0.55)'}} />}
    <div style={{fontFamily: FONT.logo, fontWeight: 700, fontSize: 30, letterSpacing: 7,
      color: dark ? 'rgba(47,29,16,0.8)' : C.gold}}>NFQ</div>
  </div>
);

/** Cinematic finish for every scene: slow push-in (camera drift), vignette and living film grain. */
export const Grade: React.FC<{dur: number; drift?: boolean; children: React.ReactNode}> = ({dur, drift = true, children}) => {
  const f = useCurrentFrame();
  const z = drift ? tw(f, [0, dur], [1, 1.025]) : 1;
  const step = Math.floor(f / 2);
  const gx = (random(`g${step}x`) - 0.5) * 80, gy = (random(`g${step}y`) - 0.5) * 80;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{scale: String(z), transformOrigin: '50% 45%'}}>{children}</AbsoluteFill>
      <AbsoluteFill style={{pointerEvents: 'none',
        background: 'radial-gradient(ellipse 78% 62% at 50% 44%, rgba(0,0,0,0) 58%, rgba(3,4,6,0.34) 86%, rgba(3,4,6,0.55) 100%)'}} />
      <AbsoluteFill style={{pointerEvents: 'none', overflow: 'hidden'}}>
        <Img src={staticFile('textures/grain.png')} style={{width: W * 1.1, height: H * 1.1, translate: `${gx - W * 0.05}px ${gy - H * 0.05}px`,
          opacity: 0.18, mixBlendMode: 'overlay'}} />
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
