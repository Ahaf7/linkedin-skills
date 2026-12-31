// Cover / thumbnail still (1080x1920). Text stays inside the Shorts safe area.
import React from 'react';
import {AbsoluteFill, Img, staticFile} from 'remotion';
import {C, FONT} from './theme';
import {DuskSky, Sea, Svg} from './library/Stage';
import {Pier} from './library/Harbor';
import {Container} from './library/Objects';
import {ShipModern} from './library/Vehicles';
import {CAST, Figure, POSES} from './library/Figure';
import {CanalTop, EverGivenTop, ExcavatorTop} from './library/Canal';
import {Derrick1938, DesertGround, DesertSky} from './library/Oil';
import {Deep} from './scenes/Ep003';
import {GpsCoverArt} from './scenes/Ep004';
import {PtCoverArt} from './scenes/Ep005';
import {PetrovCoverArt} from './film/PetrovFilm';
import {TITLE2} from './theme';

const Badge: React.FC<{logo?: string}> = ({logo}) => (logo ? (
  <Img src={staticFile(logo)} style={{position: 'absolute', left: 70, top: 80, width: 150, height: 150, borderRadius: '50%',
    boxShadow: '0 0 30px rgba(0,0,0,0.6)', border: '4px solid rgba(197,137,83,0.85)'}} />
) : (
  <div style={{position: 'absolute', left: 70, top: 96, fontFamily: FONT.logo, fontWeight: 800, fontSize: 40, letterSpacing: 10,
    color: C.gold}}>NFQ</div>
));

/** EP.001 cover: the wedged giant from above, the hourly estimate as the headline. */
const EverGivenCover: React.FC<{logo?: string}> = ({logo}) => (
  <AbsoluteFill style={{background: '#D9BE8C'}}>
    <Svg>
      <g transform="translate(540,1080) scale(1.25) translate(-540,-820)">
        <CanalTop w={520} f={0} id="cv" />
        <g transform="translate(850,517)"><ExcavatorTop L={22} swing={190} /></g>
        <g transform="translate(540,820) rotate(-50)"><EverGivenTop L={860} /></g>
      </g>
    </Svg>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.88) 0%, rgba(5,6,8,0.62) 30%, rgba(5,6,8,0) 52%)'}} />
    <div style={{position: 'absolute', top: 280, left: 70, right: 150, textAlign: 'center', direction: 'rtl'}}>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 60, color: '#ECEAE5'}}>سفينة واحدة عطّلت</div>
      <div style={{fontFamily: FONT.latin, fontWeight: 900, fontSize: 150, lineHeight: 1.05, color: C.glow, direction: 'ltr'}}>400M $</div>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 76, color: '#ECEAE5'}}>كل ساعة!</div>
    </div>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 80% 64% at 50% 46%, rgba(0,0,0,0) 56%, rgba(3,4,6,0.5) 100%)'}} />
    <Badge logo={logo} />
  </AbsoluteFill>
);

/** EP.002 cover: one focal point, the seventh derrick and its gas at dusk; the founder's chosen title (2026-12-16), the geologist's sourced words, as the headline. */
const DammamCover: React.FC<{logo?: string}> = ({logo}) => (
  <AbsoluteFill style={{background: '#1C1512'}}>
    <Svg>
      <DesertSky id="cv7" horizon={1380} mood="dusk" sun={[250, 1330]} />
      <DesertGround id="cv7" horizon={1380} f={0} />
      <g transform="translate(600,1720)"><Derrick1938 h={880} f={40} lit={1} gas={1} id="cv7d" /></g>
    </Svg>
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(5,6,8,0.9) 0%, rgba(5,6,8,0.66) 28%, rgba(5,6,8,0) 50%)'}} />
    <div style={{position: 'absolute', top: 290, left: 70, right: 150, textAlign: 'center', direction: 'rtl'}}>
      <div style={{fontFamily: FONT.display, fontWeight: 800, fontSize: 112, lineHeight: 1.2, color: C.glow, whiteSpace: 'nowrap'}}>«احفروا أعمق»…</div>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 68, lineHeight: 1.3, color: '#ECEAE5', marginTop: 14, whiteSpace: 'nowrap'}}>قرارٌ أنقذ البئر السابعة</div>
    </div>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 80% 64% at 50% 46%, rgba(0,0,0,0) 56%, rgba(3,4,6,0.5) 100%)'}} />
    <Badge logo={logo} />
  </AbsoluteFill>
);

/** EP.003 cover (brief: «الإنترنت تحت البحر» with a glowing cable in the dark): one focal point, the cable on the seabed. */
const SubseaCover: React.FC<{logo?: string}> = ({logo}) => (
  <AbsoluteFill style={{background: '#02080B'}}>
    <Deep f={48} k={1} push={0.6} />
    <AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(2,6,8,0.7) 0%, rgba(2,6,8,0.3) 30%, rgba(2,6,8,0) 46%)'}} />
    <div style={{position: 'absolute', top: 300, left: 70, right: 150, textAlign: 'center', direction: 'rtl'}}>
      <div style={{...TITLE2, fontSize: 128, lineHeight: 1.2, whiteSpace: 'nowrap'}}>الإنترنت</div>
      <div style={{...TITLE2, fontSize: 128, lineHeight: 1.2, color: C.gold, whiteSpace: 'nowrap'}}>تحت البحر</div>
    </div>
    <Badge logo={logo} />
  </AbsoluteFill>
);

export const Cover: React.FC<{slug: string; logo?: string; variant?: string}> = ({logo, variant}) => variant === 'ever-given' ? <EverGivenCover logo={logo} /> : variant === 'd7-strike' ? <DammamCover logo={logo} /> : variant === 'cs-hook' ? <SubseaCover logo={logo} /> : variant === 'petrov-film' ? <AbsoluteFill><PetrovCoverArt /><Badge logo={logo} /></AbsoluteFill> : variant === 'pt-hook' ? <AbsoluteFill><PtCoverArt /><Badge logo={logo} /></AbsoluteFill> : variant === 'gps-hook' ? (
  <AbsoluteFill><GpsCoverArt /><Badge logo={logo} /></AbsoluteFill>
) : (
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
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 64, color: '#ECEAE5'}}>صندوقٌ غيّر التجارة…</div>
      <div style={{fontFamily: FONT.display, fontWeight: 700, fontSize: 132, lineHeight: 1.15, color: C.glow, marginTop: 10}}>لكنّ سرّه<br />ليس فيه</div>
    </div>
    <AbsoluteFill style={{background: 'radial-gradient(ellipse 80% 64% at 50% 46%, rgba(0,0,0,0) 56%, rgba(3,4,6,0.5) 100%)'}} />
    <Badge logo={logo} />
  </AbsoluteFill>
);
