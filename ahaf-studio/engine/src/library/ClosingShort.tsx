// The short outro of every video from EP.002 v3 (founder standards, 2026-12-16, docs/standards.md): at most 4-5 s
// including the transition and the follow request, after a deliberate 0.4-0.7 s pause that ends the story (the last
// story scene's `hold` + `fade_out`). Narration: BRAND.endPhraseNarration ⏸ BRAND.endFollowNarration (prep checks it).
// From darkness to light: a point of light opens into the official identity image (unmodified) inside a bronze ring;
// «للقصّةِ عُمقٌ آخر.» under it; then the follow mark: a small ⊕ ring draws itself beside «تابع نَفَق» with the
// account handle under it, and a light pulse runs through it (fill from dark to light, a halo, a shine across the
// words), synced with one soft tap. No hand, no button shape, no bell, no red: readable without sound.
// The slogan is not in this outro (it is in `closing-question`, from 2026-12-21), and the 6 s official outro video is not used here (it
// alone exceeds the limit); both stay unchanged.
import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {BRAND} from '../brand';
import {C, FONT} from '../theme';
import {easeOut, fadeIn, tw} from '../lib/anim';
import {Svg} from './Stage';
import {at, SceneProps} from '../scenes/types';

const B = BRAND.color;
const ID = {cx: 0.4936, cy: 0.4924, d: 0.983}; // emblem circle inside the identity image
const BADGE = {x: 540, y: 690, d: 360};
const PHRASE_Y = 925, FOLLOW_Y = 1072, HANDLE_Y = 1152; // every word above the captions band (y < 1265)

export const ClosingShort: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c0 = at(p, 0), c1 = at(p, 1);
  // the end phrase, revealed right to left as it is read
  const ph = tw(f, [c0 - 3, c0 + 14], [0, 1], easeOut);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <OutroBadge start={0} logo={p.brand?.logo} />
      <div style={{position: 'absolute', top: PHRASE_Y, width: '100%', textAlign: 'center', direction: 'rtl', fontFamily: FONT.display,
        fontWeight: 700, fontSize: 66, color: B.lamp, lineHeight: 1.25,
        clipPath: `inset(-20% -5% -20% ${(1 - ph) * 100}%)`, opacity: 0.3 + 0.7 * ph}}>{BRAND.endPhrase}</div>
      <div style={{position: 'absolute', top: PHRASE_Y + 96, left: 540, translate: '-50% 0', height: 2, width: 260 * ph,
        background: `linear-gradient(90deg, rgba(197,137,83,0), ${B.bronzeLit}, rgba(197,137,83,0))`}} />
      <FollowMark at={c1} y={FOLLOW_Y} handleY={HANDLE_Y} />
    </AbsoluteFill>
  );
};

/** From darkness to light (from frame `start`): a point of light opens into the official identity image (unmodified)
 * inside a bronze ring. Shared by the outros. */
export const OutroBadge: React.FC<{start: number; logo?: string; y?: number; d?: number; ready?: boolean}> = (
  {start, logo, y = BADGE.y, d: D = BADGE.d, ready = false}) => {
  const f = useCurrentFrame() - start;
  const light = tw(f, [0, 16], [0, 1], easeOut);
  const flash = tw(f, [2, 8], [0, 1]) * (1 - tw(f, [8, 22], [0, 1]));
  const reveal = tw(f, [3, 17], [0, 1], easeOut); // circular reveal of the badge
  const ring = ready ? 1 : tw(f, [6, 22], [0, 1], easeOut); // `ready`: the ring is already there (the story's transition drew it)
  const size = D / ID.d, x = BADGE.x;
  return (
    <>
      <AbsoluteFill style={{opacity: light,
        background: `radial-gradient(60% 38% at 50% ${(y / 1920) * 100}%, rgba(120,81,49,0.55) 0%, rgba(27,27,25,0.9) 55%, ${B.void} 100%)`}} />
      <AbsoluteFill style={{opacity: flash,
        background: `radial-gradient(28% 16% at 50% ${(y / 1920) * 100}%, rgba(255,226,170,0.95) 0%, rgba(234,186,104,0.35) 45%, rgba(0,0,0,0) 100%)`}} />
      <Svg>
        <circle cx={x} cy={y} r={D / 2 + 16} fill="none" stroke={B.bronzeLit} strokeWidth={4}
          strokeDasharray={`${2 * Math.PI * (D / 2 + 16) * ring} 4000`} transform={`rotate(-90 ${x} ${y})`} opacity={0.9} />
        <circle cx={x} cy={y} r={D / 2 + 28} fill="none" stroke={B.bronze} strokeWidth={1.5} opacity={0.45 * ring} />
      </Svg>
      {logo ? (
        <Img src={staticFile(logo)} style={{position: 'absolute', left: x - ID.cx * size, top: y - ID.cy * size, width: size, height: size,
          clipPath: `circle(${(ID.d / 2) * 100 * reveal}% at ${ID.cx * 100}% ${ID.cy * 100}%)`, opacity: f < 0 ? 0 : 0.4 + 0.6 * reveal}} />
      ) : (
        <div style={{position: 'absolute', left: x - D / 2, top: y - D / 2, width: D, height: D, borderRadius: '50%',
          clipPath: `circle(${50 * reveal}% at 50% 50%)`, display: 'flex', flexDirection: 'column', alignItems: 'center',
          justifyContent: 'center', background: B.void}}>
          <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: D * 0.22, color: C.gold}}>{BRAND.name.ar}</div>
          <div style={{fontFamily: FONT.logo, fontWeight: 700, fontSize: D * 0.08, letterSpacing: D * 0.025, color: C.bronze}}>{BRAND.name.en}</div>
        </div>
      )}
    </>
  );
};

/** The follow mark: a small ⊕ ring draws itself beside «تابع نَفَق», the handle under it, and one light pulse runs
 * through it (synced with nfq_tap_d5 at sfx off 0.45 s). A sign, not a button. With `check` (outro from EP.004,
 * founder 2026-12-21) the + turns into ✓ right after the pulse: followed. */
export const FollowMark: React.FC<{at: number; y: number; handleY: number; check?: boolean; handleStyle?: React.CSSProperties}> = ({at: c1, y, handleY, check = false, handleStyle}) => {
  const f = useCurrentFrame();
  const fIn = tw(f, [c1 - 6, c1 + 4], [0, 1], easeOut);
  const draw = tw(f, [c1 - 4, c1 + 8], [0, 1], easeOut);
  const plus = tw(f, [c1 + 4, c1 + 10], [0, 1], easeOut);
  const P = c1 + 13;
  const fill = tw(f, [P - 2, P + 6], [0, 1], easeOut);
  const halo = tw(f, [P, P + 20], [0, 1], easeOut);
  const shine = tw(f, [P + 1, P + 17], [0, 1]);
  const R = 30, CIRC = 2 * Math.PI * R;
  const done = check ? tw(f, [P + 1, P + 9], [0, 1], easeOut) : 0;  // + folds away, ✓ draws itself
  const base = fill > 0.5 ? B.lamp : B.gold; // the words settle lit after the pulse
  return (
    <>
      <div style={{position: 'absolute', top: y, left: 540, translate: `-50% ${(1 - fIn) * 14}px`, opacity: fIn, direction: 'rtl',
        display: 'flex', alignItems: 'center', gap: 22, whiteSpace: 'nowrap'}}>
        <svg width={96} height={96} viewBox="-48 -48 96 96" style={{overflow: 'visible'}}>
          {halo > 0 && halo < 1 && <circle r={R + 46 * halo} fill="none" stroke={B.lamp} strokeWidth={5 * (1 - halo)} opacity={0.9 * (1 - halo)} />}
          <circle r={R + 8 * halo * (1 - halo) * 2} fill={B.lamp} opacity={0.18 * fill * (1 - halo * 0.5)} />
          <circle r={R} fill={fill > 0 ? B.lamp : 'none'} fillOpacity={fill} stroke={fill > 0.5 ? B.parchment : B.bronzeLit} strokeWidth={3.5}
            strokeDasharray={`${CIRC * draw} 400`} transform="rotate(-90)" />
          <g stroke={fill > 0.5 ? C.ink : B.lamp} strokeWidth={4.5} strokeLinecap="round" opacity={1 - done}
            transform={`rotate(${45 * done}) scale(${1 - 0.6 * done})`}>
            <line x1={-13 * plus} x2={13 * plus} y1={0} y2={0} />
            <line x1={0} x2={0} y1={-13 * plus} y2={13 * plus} />
          </g>
          {done > 0 && <path d="M -13 1 L -4 10 L 14 -9" fill="none" stroke={C.ink} strokeWidth={5.5} strokeLinecap="round"
            strokeLinejoin="round" pathLength={1} strokeDasharray={`${done} 2`} />}
        </svg>
        <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 56, lineHeight: 1.2, paddingBottom: 6,
          backgroundImage: `linear-gradient(100deg, ${base} 0%, ${base} ${100 - shine * 180}%, ${B.parchment} ${120 - shine * 180}%, ${shine > 0 ? B.parchment : base} ${140 - shine * 180}%, ${base} ${160 - shine * 180}%)`,
          WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent'}}>{BRAND.followLabel}</div>
      </div>
      <div style={{position: 'absolute', top: handleY, width: '100%', textAlign: 'center', fontFamily: FONT.latin, fontWeight: 700, fontSize: 36,
        letterSpacing: 1, color: C.silver, direction: 'ltr', opacity: tw(f, [c1 + 2, c1 + 12], [0, 1]), ...handleStyle}}>{BRAND.handle}</div>
    </>
  );
};
