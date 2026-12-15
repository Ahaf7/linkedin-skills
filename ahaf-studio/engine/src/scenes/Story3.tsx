// Scenes s09–s12: the irony, the legacy, the question, the outro.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {C, FONT} from '../theme';
import {draw, easeOut, fadeIn, pop, tw} from '../lib/anim';
import {Label, NoirBg, Svg} from '../library/Stage';
import {Spotlight} from '../library/Harbor';
import {CAST, POSES, posesAt, Figure} from '../library/Figure';
import {Container, Paper, Stamp} from '../library/Objects';
import {Globe} from '../library/Maps';
import {at, SceneProps} from './types';

// ------------------------------------------------------------------ s09 the standard left his box out
export const SizeCompare: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const k = 18, X = 150;
  const slide = (start: number) => tw(f, [start, start + 12], [-900, 0], easeOut);
  const row = (y: number, ft: number, start: number, node: React.ReactNode) => (
    <g transform={`translate(${X + slide(start)},${y})`} opacity={fadeIn(f, start, 4)}>{node}</g>
  );
  const check = (x: number, y: number, start: number) => (
    <g transform={`translate(${x},${y}) scale(${pop(f, start, 10)})`}>
      <circle r={34} fill={C.green} stroke={C.ink} strokeWidth={5} />
      <path d="M -15 0 l 10 11 l 20 -22" stroke={C.paper} strokeWidth={8} fill="none" strokeLinecap="round" strokeLinejoin="round" />
    </g>
  );
  const xAt = c2 + 14;
  return (
    <AbsoluteFill>
      <NoirBg grid={false} />
      <Svg>
        <Spotlight cx={900} cy={1060} rx={300} ry={380} id="s09" opacity={0.2} />
        <Spotlight cx={500} cy={800} rx={560} ry={520} id="s09b" color="#A2B8C4" opacity={0.1} />
        <text x={540} y={560} textAnchor="middle" fontFamily={FONT.display} fontWeight={700} fontSize={260} fill={C.rust}
          opacity={1 - tw(f, [c1, c1 + 8], [0, 1])} style={{scale: String(pop(f, 2, 12)), transformOrigin: '540px 470px'}}>؟</text>
        {f >= c1 && (
          <>
            {row(560, 20, c1, <Container ft={20} k={k} color="#2E5E7E" label="20 FT" />)}
            {row(800, 40, c1 + 6, <Container ft={40} k={k} color={C.rust} label="40 FT" />)}
            {check(X + 20 * k + 60, 480, c1 + 14)}
            {check(X + 40 * k - 34, 604, c1 + 18)}
            {f >= c2 && row(1040, 35, c2, <Container ft={35} k={k} kind="aluminum" label="35 FT" labelColor={C.ink} />)}
            {f >= xAt && (
              <g stroke={C.red} strokeWidth={16} strokeLinecap="round">
                <line x1={X - 10} y1={1040 - 160} x2={X + 35 * k + 10} y2={1040 + 10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={draw(f, xAt, 6)} />
                <line x1={X + 35 * k + 10} y1={1040 - 160} x2={X - 10} y2={1040 + 10} pathLength={1} strokeDasharray="1 1" strokeDashoffset={draw(f, xAt + 5, 6)} />
              </g>
            )}
          </>
        )}
        <Figure f={f} x={900} y={1190} scale={0.85} seed="mc60b" outfit={CAST.mclean1960s} facing={-1}
          pose={posesAt(f, [[0, POSES.stand], [xAt + 4, POSES.stand], [xAt + 14, POSES.shrug]])} expr={f < xAt ? 'neutral' : 'smile'} />
      </Svg>
      {f >= c1 && <Label text="مقاييس ISO" x={540} y={200} f={f} at={c1 + 2} size={50} />}
      {f >= c2 && <Label text="صندوق ماكلين" x={X + (35 * k) / 2} y={1080} f={f} at={c2 + 10} size={36} />}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s10 the legacy, on a globe
export const GlobeNetwork: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const n = Math.round(tw(f, [c1, c1 + 22], [0, 80], easeOut));
  return (
    <AbsoluteFill>
      <NoirBg grid={false} />
      <Svg>
        <g opacity={fadeIn(f, 0, 10)} style={{scale: String(tw(f, [0, p.dur], [0.94, 1.02])), transformOrigin: '540px 780px'}}>
          <Globe cx={540} cy={780} r={390} rot={[tw(f, [0, p.dur], [32, 62]), 16]}
            lanes={tw(f, [c1, c1 + 36], [0, 1])} ports={tw(f, [c2, c2 + 24], [0, 1])} />
        </g>
      </Svg>
      <div style={{position: 'absolute', top: 120, width: '100%', textAlign: 'center', opacity: fadeIn(f, c1, 6)}}>
        <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 46, color: C.paper, direction: 'rtl'}}>أكثر من</div>
        <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 150, lineHeight: 1, color: C.amber}}>{n}%</div>
      </div>
      {f >= c2 && <Label text="من بضائع التجارة العالمية تُنقل بحرًا" x={540} y={1190} f={f} at={c2} size={40} />}
      <div style={{position: 'absolute', left: 70, top: 1220 - 40, fontFamily: FONT.latin, fontSize: 22, color: 'rgba(241,233,216,0.55)',
        opacity: fadeIn(f, c1 + 10, 8), display: f >= c2 ? 'none' : 'block'}}>Source: UNCTAD, Review of Maritime Transport 2026</div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s11 the question + call to comment
const Icon: React.FC<{kind: 'like' | 'comment' | 'bell'; x: number; y: number; s: number}> = ({kind, x, y, s}) => (
  <g transform={`translate(${x},${y}) scale(${s})`}>
    <circle r={62} fill={C.noir2} stroke={C.glow} strokeWidth={5} />
    {kind === 'like' && (
      <path d="M -26 -2 h 12 v 34 h -12 z M -10 -2 l 14 -28 c 8 -2 12 4 10 12 l -4 12 h 22 c 6 0 10 6 8 12 l -8 22 c -2 4 -6 6 -10 6 h -32 z"
        fill={C.paper} />
    )}
    {kind === 'comment' && (
      <path d="M -32 -26 h 64 a 8 8 0 0 1 8 8 v 34 a 8 8 0 0 1 -8 8 h -34 l -18 16 v -16 h -12 a 8 8 0 0 1 -8 -8 v -34 a 8 8 0 0 1 8 -8 z" fill={C.paper} />
    )}
    {kind === 'bell' && (
      <path d="M 0 -34 c 18 0 28 14 28 30 v 18 l 8 10 h -72 l 8 -10 v -18 c 0 -16 10 -30 28 -30 z M -9 30 a 9 9 0 0 0 18 0 z" fill={C.paper} />
    )}
  </g>
);

export const Cta: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const opt = (y: number, text: string, start: number, color: string) => (
    <div style={{position: 'absolute', right: 150, top: y, width: 600, opacity: fadeIn(f, start, 6), translate: `${tw(f, [start, start + 10], [40, 0])}px 0`,
      background: '#FFF8EA', border: `5px solid ${C.ink}`, borderRadius: 22, padding: '18px 28px', direction: 'rtl',
      fontFamily: FONT.display, fontWeight: 700, fontSize: 46, color: C.ink, display: 'flex', alignItems: 'center', gap: 22}}>
      <span style={{width: 26, height: 26, borderRadius: 13, background: color, flex: 'none', border: `4px solid ${C.ink}`}} />{text}
    </div>
  );
  return (
    <AbsoluteFill>
      <NoirBg grid={false} />
      <Svg>
        <Spotlight cx={260} cy={1000} rx={330} ry={420} id="s11" opacity={0.22} />
        <g transform={`translate(260,700) scale(${pop(f, 0, 10) * 0.55})`}>
          <Paper w={420} h={540} title="PATENT" lines={8} rot={-5} />
          <g transform="translate(0,40)"><Stamp text="ROYALTY-FREE" sub="بلا رسوم" /></g>
        </g>
        <Figure f={f} x={250} y={1190} scale={1.0} seed="mc60c" outfit={CAST.mclean1960s}
          pose={posesAt(f, [[0, POSES.present], [c1, POSES.present], [c1 + 10, POSES.think]])} expr={f < c1 ? 'smile' : 'thinking'} />
        {f >= c2 && (
          <>
            <Icon kind="like" x={560} y={1040} s={pop(f, c2, 10)} />
            <Icon kind="comment" x={720} y={1040} s={pop(f, c2 + 4, 10)} />
            <Icon kind="bell" x={880} y={1040} s={pop(f, c2 + 8, 10)} />
          </>
        )}
      </Svg>
      <div style={{position: 'absolute', top: 170, width: '100%', textAlign: 'center', direction: 'rtl', fontFamily: FONT.display,
        fontWeight: 700, fontSize: 58, color: C.paper, opacity: fadeIn(f, 2, 8)}}>لو كنت مكانه…</div>
      {opt(330, 'أتيحها للعالم مجانًا', c1 + 4, C.green)}
      {opt(450, 'أبيعها وأربح منها', c1 + 10, C.rust)}
      {f >= c2 && (
        <div style={{position: 'absolute', left: 480, width: 480, top: 1110, textAlign: 'center', direction: 'rtl', fontFamily: FONT.display,
          fontWeight: 700, fontSize: 34, color: C.paper, opacity: fadeIn(f, c2 + 8, 6)}}>أعجبك؟ اشترك وعلّق</div>
      )}
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s12 outro: the logo and the official slogan
export const Outro: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const lines = ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكّلتْ عالمَنا الحالي.'];
  const logo = p.brand?.logo;
  const reveal = tw(f, [0, 20], [0, 1], easeOut);
  const sweep = tw(f, [8, 44], [-30, 130]);
  const line = tw(f, [4, 26], [0, 1], easeOut);
  const D = 640;
  return (
    <AbsoluteFill style={{background: C.black}}>
      <AbsoluteFill style={{background: 'radial-gradient(52% 30% at 50% 31%, rgba(162,184,196,0.14) 0%, rgba(0,0,0,0) 72%)'}} />
      {logo ? (
        <div style={{position: 'absolute', left: 540 - D / 2, top: 280, width: D, height: D, borderRadius: '50%', overflow: 'hidden',
          opacity: reveal, scale: String(tw(f, [0, p.dur], [1.07, 1])), boxShadow: '0 0 90px rgba(162,184,196,0.16)'}}>
          <Img src={staticFile(logo)} style={{width: D, height: D}} />
          <div style={{position: 'absolute', inset: 0, mixBlendMode: 'screen',
            background: `linear-gradient(112deg, rgba(255,255,255,0) ${sweep - 16}%, rgba(230,236,240,0.24) ${sweep}%, rgba(255,255,255,0) ${sweep + 16}%)`}} />
        </div>
      ) : (
        <div style={{position: 'absolute', top: 470, width: '100%', textAlign: 'center', opacity: fadeIn(f, 0, 10),
          scale: String(tw(f, [0, 24], [1.08, 1], easeOut))}}>
          <div style={{fontFamily: FONT.logo, fontWeight: 800, fontSize: 168, letterSpacing: 26, color: C.silver, paddingLeft: 26}}>AHAF</div>
          <div style={{height: 5, width: 420 * line, margin: '6px auto 18px',
            background: `linear-gradient(90deg, rgba(232,201,138,0), ${C.glow} 50%, rgba(232,201,138,0))`}} />
          <div style={{fontFamily: FONT.logo, fontWeight: 600, fontSize: 34, letterSpacing: 16, color: C.silverDim, paddingLeft: 16}}>DOCUMENTARY</div>
        </div>
      )}
      <div style={{position: 'absolute', top: logo ? 975 : 860, width: '100%', textAlign: 'center', direction: 'rtl'}}>
        {lines.map((t, i) => (
          <div key={i} style={{fontFamily: FONT.arabic, fontWeight: 700, fontSize: 64, lineHeight: 1.5, color: i === 0 ? C.glow : '#E9E7E2',
            textShadow: '0 0 18px rgba(162,184,196,0.18)',
            opacity: fadeIn(f, at(p, i) - 2, 8), translate: `0 ${tw(f, [at(p, i) - 2, at(p, i) + 8], [16, 0])}px`}}>{t}</div>
        ))}
      </div>
      {/* channel signature, after the slogan (founder rule: «بطريقة AHAF» shown on screen) */}
      <div style={{position: 'absolute', top: logo ? 1290 : 1180, width: '100%', textAlign: 'center', direction: 'rtl',
        opacity: fadeIn(f, at(p, 2) + 16, 10), translate: `0 ${tw(f, [at(p, 2) + 16, at(p, 2) + 28], [12, 0])}px`}}>
        <span style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 46, color: '#E9E7E2'}}>بطريقة </span>
        <span style={{fontFamily: FONT.logo, fontWeight: 800, fontSize: 44, letterSpacing: 8, color: C.silver, paddingRight: 8}}>AHAF</span>
        <div style={{height: 3, width: 300, margin: '8px auto 0', background: `linear-gradient(90deg, rgba(232,201,138,0), ${C.glow} 50%, rgba(232,201,138,0))`}} />
      </div>
    </AbsoluteFill>
  );
};
