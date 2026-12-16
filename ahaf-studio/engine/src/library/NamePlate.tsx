// Bilingual name plate (founder standards, 2026-12-16): a foreign person, company or place is shown in Arabic and in
// its original English the first time it appears: the Arabic name in the main font, the English one smaller under it.
// An Arabic name (en omitted) uses the same plate. Optional `role` sits above in small bronze letters.
// Readability rule: the plate is its own dark field, never text over drawing.
import React from 'react';
import {BRAND} from '../brand';
import {C, FONT} from '../theme';

const B = BRAND.color;

export const NamePlate: React.FC<{
  ar: string; en?: string; role?: string; x: number; y: number; o?: number; size?: number;
  anchor?: 'center' | 'right' | 'left'; accent?: string;
}> = ({ar, en, role, x, y, o = 1, size = 48, anchor = 'center', accent = B.bronzeLit}) => (
  <div style={{position: 'absolute', left: x, top: y, opacity: o,
    translate: anchor === 'center' ? '-50% 0' : anchor === 'right' ? '-100% 0' : '0 0',
    background: 'rgba(18,16,14,0.86)', borderRadius: 14, padding: `${size * 0.2}px ${size * 0.5}px ${size * 0.26}px`,
    borderBottom: `3px solid ${accent}`, display: 'flex', flexDirection: 'column', alignItems: 'center', whiteSpace: 'nowrap',
    boxShadow: '0 6px 24px rgba(0,0,0,0.35)'}}>
    {role ? <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: size * 0.56, color: B.gold, direction: 'rtl', lineHeight: 1.2}}>{role}</div> : null}
    <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: size, color: C.paper, direction: 'rtl', lineHeight: 1.2}}>{ar}</div>
    {en ? <div style={{fontFamily: FONT.latin, fontWeight: 600, fontSize: size * 0.6, color: C.silver, direction: 'ltr', letterSpacing: size * 0.01,
      lineHeight: 1.25, marginTop: size * 0.04}}>{en}</div> : null}
  </div>
);
