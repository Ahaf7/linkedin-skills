// Dev-only model sheet: the cast in key poses and the vehicles, for visual review (npx remotion still Sheet).
import React from 'react';
import {AbsoluteFill} from 'remotion';
import {Svg} from '../library/Stage';
import {CAST, Expr, Figure, POSES, Pose} from '../library/Figure';
import {EverGivenSide, ShipIdealX, ShipModern} from '../library/Vehicles';
import {DredgerTop, EverGivenTop, ExcavatorTop, TugTop} from '../library/Canal';
import {Factory, QuayCrane, StoreShelf, TruckModern, Warehouse} from '../library/Supply';

export const Sheet: React.FC<{page?: number}> = ({page = 0}) => {
  const cast = Object.keys(CAST);
  const poses: [string, Pose, Expr][] = [['stand', POSES.stand, 'neutral'], ['think', POSES.think, 'thinking'], ['point', POSES.point, 'smile'],
    ['shrug', POSES.shrug, 'smile'], ['watch', POSES.watch, 'worried'], ['carry', POSES.carryShoulder, 'determined']];
  return (
    <AbsoluteFill style={{background: '#E9DFCB'}}>
      <Svg>
        {page === 0 && cast.map((k, i) => (
          <g key={k}>
            <Figure f={0} x={110 + (i % 4) * 250} y={480 + Math.floor(i / 4) * 470} scale={1} pose={POSES.stand} outfit={CAST[k]}
              expr={k.startsWith('mclean19') && k !== 'mclean1937' ? 'smile' : 'neutral'} seed={k} />
            <text x={110 + (i % 4) * 250} y={520 + Math.floor(i / 4) * 470} fontSize={26} textAnchor="middle" fontFamily="AHAF Inter">{k}</text>
          </g>
        ))}
        {page === 0 && (
          <g transform="translate(540,1700) scale(3.2)">
            <Figure f={0} x={0} y={0} pose={POSES.stand} outfit={CAST.mclean1960s} expr="smile" seed="big" shadow={false} />
          </g>
        )}
        {page === 1 && poses.map(([n, p, e], i) => (
          <g key={n}>
            <Figure f={0} x={180 + (i % 3) * 330} y={520 + Math.floor(i / 3) * 520} pose={p} outfit={i % 2 ? CAST.mclean1955 : CAST.dockworker} expr={e} seed={n} />
            <text x={180 + (i % 3) * 330} y={570 + Math.floor(i / 3) * 520} fontSize={28} textAnchor="middle" fontFamily="AHAF Inter">{n}</text>
          </g>
        ))}
        {page === 1 && <g transform="translate(60,1700)"><ShipIdealX L={960} /></g>}
        {page === 2 && (
          <g>
            <g transform="translate(540,300) rotate(-20)"><EverGivenTop L={960} /></g>
            <g transform="translate(60,800)"><EverGivenSide L={960} /></g>
            <g transform="translate(60,1050)"><ShipModern L={690} tiers={6} seed="gen2" /></g>
            <g transform="translate(150,1250)"><TugTop L={140} /></g>
            <g transform="translate(450,1250)"><DredgerTop L={260} /></g>
            <g transform="translate(860,1250)"><ExcavatorTop L={120} swing={150} /></g>
            <g transform="translate(160,1550)"><QuayCrane /></g>
            <g transform="translate(400,1550)"><Warehouse /></g>
            <g transform="translate(640,1550)"><Factory smoke={0.5} /></g>
            <g transform="translate(880,1550)"><StoreShelf empty={0.4} /></g>
            <g transform="translate(420,1820)"><TruckModern /></g>
          </g>
        )}
      </Svg>
    </AbsoluteFill>
  );
};
