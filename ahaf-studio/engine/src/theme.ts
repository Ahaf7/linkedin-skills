// AHAF visual identity v1 (draft, awaiting the founder's approval): palette taken from the channel logo
// (black field, silver rim and wordmark, ice-blue glow, warm amber light). One place for colours and fonts.
import {loadFont} from '@remotion/fonts';
import {staticFile} from 'remotion';

export const C = {
  ink: '#1B1A17',
  paper: '#F1E9D8',
  paperShade: '#E2D5BA',
  noir: '#0A0E13',
  noir2: '#18222C',
  black: '#050608', // logo field
  silver: '#CFCDC7', // logo rim and wordmark
  silverDim: '#8D8B86',
  ice: '#A2B8C4', // logo glow (question mark, network)
  glow: '#E8C98A', // warm light under the wordmark
  amber: '#E0A43A', // brand accent
  amberSoft: '#F3D49A',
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
};

export const FONT = {
  arabic: 'AHAF Naskh', // subtitles, body (Noto Naskh Arabic, OFL)
  display: 'AHAF Messiri', // Arabic titles and labels (El Messiri, OFL)
  logo: 'AHAF Cinzel', // Latin wordmark (Cinzel, OFL)
  latin: 'AHAF Inter', // Latin labels and numbers (Inter, OFL)
};

let loaded: Promise<unknown> | null = null;
export const loadFonts = () => {
  if (!loaded) {
    loaded = Promise.all([
      loadFont({family: FONT.arabic, url: staticFile('fonts/NotoNaskhArabic.ttf'), weight: '100 900'}),
      loadFont({family: FONT.display, url: staticFile('fonts/ElMessiri.ttf'), weight: '400 700'}),
      loadFont({family: FONT.logo, url: staticFile('fonts/Cinzel.ttf'), weight: '400 900'}),
      loadFont({family: FONT.latin, url: staticFile('fonts/Inter.ttf'), weight: '100 900'}),
    ]);
  }
  return loaded;
};

// Shorts safe area (1080x1920): keep text out of the bottom 22% and the right 13%.
export const SAFE = {left: 70, right: 150, top: 150, bottom: 430};
