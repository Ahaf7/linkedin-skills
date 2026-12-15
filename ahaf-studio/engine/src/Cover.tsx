// Cover / thumbnail still (1080x1920). Text stays inside the Shorts safe area.
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {C, FONT} from './theme';
import {DuskSky, Sea, Svg} from './library/Stage';
import {Pier} from './library/Harbor';
import {Container} from './library/Objects';
import {ShipModern} from './library/Vehicles';
import {CAST, Figure, POSES} from './library/Figure';

export const Cover: React.FC<{slug: string; logo?: string}> = ({logo}) => (
  <AbsoluteFill>
    <DuskSky horizon={1330} />
    <Svg>
      <Sea y={1330} f={0} />
      <g transform="translate(-420,1330)" opacity={0.95}><ShipModern L={1500} tiers={6} seed="cover" /></g>
      <rect x={0} y={0} width={1080} height={1920} fill="rgba(14,22,32,0.35)" />
      <g transform="translate(110,1180) rotate(-4)">
        <Container ft={40} k={20} color={C.rust} stroke={5} />
        <rect x={-8} y={-190} width={816} height={198} fill="none" stroke={C.glow} strokeWidth={6} strokeDasharray="22 14" />
      </g>
      <Pier x={-100} y={1560} w={1300} bollard={180} />
      <Figure f={0} x={850} y={1640} scale={1.4} seed="cov" outfit={CAST.mclean1960s} facing={-1} pose={POSES.think} expr="thinking" />
    </Svg>
    <div style={{position: 'absolute', top: 260, left: 70, right: 150, textAlign: 'center', direction: 'rtl'}}>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 64, color: '#ECEAE5', textShadow: '0 4px 18px rgba(0,0,0,0.6)'}}>صندوقٌ غيّر التجارة…</div>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 132, lineHeight: 1.15, color: C.glow,
        textShadow: '0 6px 24px rgba(0,0,0,0.55)', marginTop: 10}}>لكنّ سرّه<br />ليس فيه</div>
    </div>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 80% 64% at 50% 46%, rgba(0,0,0,0) 56%, rgba(3,4,6,0.5) 100%)'}} />
    {logo ? (
      <Img src={staticFile(logo)} style={{position: 'absolute', left: 70, top: 80, width: 150, height: 150, borderRadius: '50%',
        boxShadow: '0 0 30px rgba(0,0,0,0.6)', border: '4px solid rgba(207,205,199,0.75)'}} />
    ) : (
      <div style={{position: 'absolute', left: 70, top: 96, fontFamily: FONT.logo, fontWeight: 800, fontSize: 40, letterSpacing: 10,
        color: 'rgba(214,212,206,0.9)'}}>AHAF</div>
    )}
  </AbsoluteFill>
);
