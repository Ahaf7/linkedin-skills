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
  ivory: '#F6EEDD', // Warm Ivory: text in the dark band
  navy: '#16243A', // Deep Navy
  teal: '#4F7E7C', // Muted Teal
  sand: '#C9A97E', // Earthy Sand
};

export const FONT = {
  // founder (2026-12-16): one wide, soft, bold Arabic sans for every written word: Almarai (OFL), Bold/ExtraBold.
  // It replaced Noto Naskh (subtitles) and El Messiri (titles); no black shadows or boxes behind text.
  arabic: 'AHAF Almarai', // subtitles, body
  display: 'AHAF Almarai', // Arabic titles and labels
  logo: 'AHAF Cinzel', // Latin wordmark (Cinzel, OFL)
  latin: 'AHAF Inter', // Latin labels and numbers (Inter, OFL)
};

let loaded: Promise<unknown> | null = null;
export const loadFonts = () => {
  if (!loaded) {
    loaded = Promise.all([
      loadFont({family: FONT.arabic, url: staticFile('fonts/Almarai-Regular.ttf'), weight: '400'}),
      loadFont({family: FONT.arabic, url: staticFile('fonts/Almarai-Bold.ttf'), weight: '700'}),
      loadFont({family: FONT.arabic, url: staticFile('fonts/Almarai-ExtraBold.ttf'), weight: '800'}),
      loadFont({family: FONT.logo, url: staticFile('fonts/Cinzel.ttf'), weight: '400 900'}),
      loadFont({family: FONT.latin, url: staticFile('fonts/Inter.ttf'), weight: '100 900'}),
    ]);
  }
  return loaded;
};

// Shorts safe area (1080x1920): keep text out of the bottom 22% and the right 13%.
export const SAFE = {left: 70, right: 150, top: 150, bottom: 430};
/** Founder's hybrid directive (2026-12-18): on-screen text sits in a dark contrasting band, warm-ivory ink, no shadow
 * on the letters. Readability before beauty. Spread into any text block: {...BAND}. */
export const BAND: React.CSSProperties = {background: 'rgba(20,19,17,0.68)', borderRadius: 18, color: C.ivory};
