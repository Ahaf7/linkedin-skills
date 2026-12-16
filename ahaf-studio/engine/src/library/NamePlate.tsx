// Bilingual name label (founder standards, 2026-12-16): a foreign person, company or place is shown in Arabic and in
// its original English the first time it appears: the Arabic name in the main font, the English one smaller under it.
// An Arabic name (en omitted) uses the same label. Optional `role` sits above in small bronze letters.
// No dark plate and no shadow behind the words (founder, 2026-12-16): the text sits on the picture over a thin bronze
// rule; `tone` picks the ink for the backdrop: light (default) on dark picture, dark umber on bright sky or sand.
import React from 'react';
import {BRAND} from '../brand';
import {C, FONT} from '../theme';

const B = BRAND.color;

export const NamePlate: React.FC<{
  ar: string; en?: string; role?: string; x: number; y: number; o?: number; size?: number;
  anchor?: 'center' | 'right' | 'left'; accent?: string; tone?: 'light' | 'dark';
}> = ({ar, en, role, x, y, o = 1, size = 48, anchor = 'center', accent = B.bronzeLit, tone = 'light'}) => {
  const dark = tone === 'dark';
  return (
    <div style={{position: 'absolute', left: x, top: y, opacity: o,
      translate: anchor === 'center' ? '-50% 0' : anchor === 'right' ? '-100% 0' : '0 0',
      padding: `${size * 0.1}px ${size * 0.2}px ${size * 0.22}px`,
      borderBottom: `3px solid ${accent}`, display: 'flex', flexDirection: 'column', alignItems: 'center', whiteSpace: 'nowrap'}}>
      {role ? <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: size * 0.56, color: dark ? '#7A4520' : B.gold,
        direction: 'rtl', lineHeight: 1.3}}>{role}</div> : null}
      <div style={{fontFamily: FONT.display, fontWeight: 800, fontSize: size, color: dark ? C.umber : C.paper, direction: 'rtl',
        lineHeight: 1.3, whiteSpace: 'pre-line', textAlign: 'center'}}>{ar}</div>
      {en ? <div style={{fontFamily: FONT.latin, fontWeight: 600, fontSize: size * 0.6, color: dark ? '#4A3020' : C.silver,
        direction: 'ltr', letterSpacing: size * 0.01, lineHeight: 1.25, marginTop: size * 0.04}}>{en}</div> : null}
    </div>
  );
};
