import type React from 'react';
// Colours and fonts for every scene. Brand accents come from brand.ts (نَفَقْ | NFQ, official identity 2026-12-15);
// the documentary colours (sea, sky, steel, paper...) stay natural: the identity never turns every scene gold.
import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';
import {BRAND} from './brand';

const B = BRAND.color;

export const C = {
  ink: '#1B1A17',
  umber: '#2B1A0E', // dark warm text on bright picture (no boxes or shadows behind text, founder 2026-12-16)
  paper: '#F1E9D8',
  paperShade: '#E2D5BA',
  noir: '#0A0E13',
  noir2: '#18222C',
  black: '#050608',
  silver: '#E8DDCB', // light warm neutral for labels (parchment, dimmed)
  silverDim: '#A89C8B', // secondary labels, sources
  ice: '#A2B8C4', // cool data colour: second series, alternatives (contrast with the bronze-gold lead)
  glow: B.lamp, // headline numbers, titles
  amber: B.bronzeLit, // brand accent: underlines, routes, highlights
  amberSoft: B.amber,
  bronze: B.bronze,
  gold: B.gold,
  parchment: B.parchment,
  charcoal: B.charcoal,
  rust: '#B4472D',
  rustDark: '#7E2E1D',
  steel: '#5F7A88',
  aluminum: '#C7CDD1',
  aluminumDark: '#8E979D',
  sea: '#2C5D6E',
  seaDeep: '#163644',
  sky1: '#F4BE76',
  sky2: '#D9774F',
  sky3: '#3C3552',
  blueprint: '#1E4A73',
  green: '#3F6B4A',
  cream: '#EFE3C2',
  red: '#C0392B',
  // the six identity colours of the hybrid directive (2026-12-18): charcoal (B.charcoal) and aged gold (B.gold) above
  ivory: '#EEE4CE', // Warm Ivory: all light text (founder 2026-12-18: ivory, never pure white)
  navy: '#16243A', // Deep Navy
  teal: '#4F7E7C', // Muted Teal
  sand: '#C9A97E', // Earthy Sand
};

export const FONT = {
  // founder's type decision (2026-12-18, approved after the moving sample projects/type-test): Reem Kufi Bold for
  // titles, El Messiri SemiBold for subtitles and body, El Messiri Bold for numbers, dates and statistics, Aref Ruqaa
  // only for manuscripts, letters and historical quotes. It replaced Almarai (2026-12-16), kept for old projects.
  arabic: 'NFQ El Messiri', // subtitles (600), labels and body (700); numbers, dates, statistics (700)
  display: 'NFQ Reem Kufi', // Arabic titles, names on a NamePlate, outro lines (700)
  logo: 'AHAF Cinzel', // Latin wordmark (Cinzel, OFL)
  latin: 'AHAF Inter', // Latin words only (an original name under its Arabic); digits stay in El Messiri
  kufi: 'NFQ Reem Kufi', // = display
  messiri: 'NFQ El Messiri', // = arabic
  ruqaa: 'NFQ Aref Ruqaa', // manuscripts, letters and historical quotes only, as a dramatic exception (Aref Ruqaa, OFL)
  almarai: 'AHAF Almarai', // retired 2026-12-18 (Almarai, OFL)
};

let loaded: Promise<unknown> | null = null;
export const loadFonts = () => {
  if (!loaded) {
    loaded = Promise.all([
      loadFont({family: FONT.almarai, url: staticFile('fonts/Almarai-Regular.ttf'), weight: '400'}),
      loadFont({family: FONT.almarai, url: staticFile('fonts/Almarai-Bold.ttf'), weight: '700'}),
      loadFont({family: FONT.almarai, url: staticFile('fonts/Almarai-ExtraBold.ttf'), weight: '800'}),
      loadFont({family: FONT.logo, url: staticFile('fonts/Cinzel.ttf'), weight: '400 900'}),
      loadFont({family: FONT.latin, url: staticFile('fonts/Inter.ttf'), weight: '100 900'}),
      loadFont({family: FONT.kufi, url: staticFile('fonts/ReemKufi.ttf'), weight: '400 700'}),
      loadFont({family: FONT.messiri, url: staticFile('fonts/ElMessiri.ttf'), weight: '400 700'}),
      loadFont({family: FONT.ruqaa, url: staticFile('fonts/ArefRuqaa-Bold.ttf'), weight: '700'}),
    ]);
  }
  return loaded;
};

/** Mute a drawn colour toward its own grey and a little darker (founder 2026-12-18: bright carrier colours read as a
 * toy; the NFQ world is muted). keep = share of chroma kept, dark = brightness kept. */
export const mute = (hex: string, keep = 0.62, dark = 0.84): string => {
  const n = parseInt(hex.slice(1), 16);
  const rgb = [(n >> 16) & 255, (n >> 8) & 255, n & 255];
  const y = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2];
  return '#' + rgb.map((v) => Math.round(Math.max(0, Math.min(255, (y + (v - y) * keep) * dark))).toString(16).padStart(2, '0')).join('');
};

// Shorts safe area (1080x1920): keep text out of the bottom 22% and the right 13%.
export const SAFE = {left: 70, right: 150, top: 150, bottom: 430};
/** Founder's hybrid directive (2026-12-18): on-screen text sits in a dark contrasting band, warm-ivory ink. Type v2
 * (approved 2026-12-18): a slimmer band with a smaller radius; light text gets a thin dark edge (about half of the first
 * trial) and a soft cinematic shadow; one key word per line may turn aged gold. Spread into any text block: {...BAND}. */
export const BAND: React.CSSProperties = {background: 'rgba(20,19,17,0.62)', borderRadius: 11, color: C.ivory};
export const SOFT_SHADOW = '0 3px 18px rgba(0,0,0,0.42), 0 1px 3px rgba(0,0,0,0.30)';
export const EDGE = (px: number): React.CSSProperties => ({WebkitTextStroke: `${px}px rgba(20,17,14,0.55)`, paintOrder: 'stroke fill'});
/** Titles (Reem Kufi Bold) and numbers (El Messiri Bold) straight on the picture, over a soft scrim where needed. */
export const TITLE2: React.CSSProperties = {fontFamily: FONT.kufi, fontWeight: 700, color: C.ivory, textShadow: SOFT_SHADOW,
  direction: 'rtl', lineHeight: 1.25, ...EDGE(6)};
export const NUM2: React.CSSProperties = {fontFamily: FONT.messiri, fontWeight: 700, color: C.ivory, textShadow: SOFT_SHADOW,
  direction: 'rtl', lineHeight: 1.2, ...EDGE(5)};
/** Subtitles, attributions and short lines in the band (El Messiri SemiBold). A source attribution comes in about 1 s
 * after the subtitle line it sits with, smaller than the subtitle (founder 2026-12-18: never splitting the eye). */
export const BAND2: React.CSSProperties = {...BAND,
  fontFamily: FONT.messiri, fontWeight: 600, textShadow: '0 2px 10px rgba(0,0,0,0.35)'};
