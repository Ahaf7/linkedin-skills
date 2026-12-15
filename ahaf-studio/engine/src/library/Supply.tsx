// Supply-chain vignettes (side views, generic, no brands): quay crane, warehouse, factory, modern truck, store shelf.
// Each fits a ~200 x 150 box; origin = bottom centre.
import React from 'react';
import {C} from '../theme';
import {Container, boxColor} from './Objects';

const ink = C.ink;
const sw = 4;

/** Ship-to-shore gantry crane over a stack of boxes. */
export const QuayCrane: React.FC<{busy?: number}> = ({busy = 0}) => (
  <g>
    <rect x={-100} y={-6} width={200} height={6} fill="#5E5A52" />
    <path d="M -70 0 L -70 -120 M -20 0 L -20 -120 M -90 -120 L 95 -120 M -70 -120 L -45 -150 L -20 -120" stroke="#C9822B" strokeWidth={9} fill="none" strokeLinejoin="round" />
    <path d="M -70 0 L -70 -120 M -20 0 L -20 -120 M -90 -120 L 95 -120 M -70 -120 L -45 -150 L -20 -120" stroke={ink} strokeWidth={2} fill="none" />
    <rect x={20 + busy * 50} y={-128} width={18} height={14} fill="#3B3B3B" />
    <line x1={29 + busy * 50} x2={29 + busy * 50} y1={-114} y2={-70} stroke={ink} strokeWidth={2} />
    <g transform={`translate(${16 + busy * 50},-60)`}><Container ft={20} k={1.3} color={C.rust} stroke={1.5} /></g>
    {[0, 1, 2].map((r) => [0, 1].map((t) => (
      <g key={`${r}${t}`} transform={`translate(${-5 + r * 34},${-6 - t * 14})`}><Container ft={20} k={1.6} color={boxColor(`qc${r}${t}`)} stroke={1.5} /></g>
    )))}
  </g>
);

/** Distribution warehouse with roll-up doors and pallets waiting. */
export const Warehouse: React.FC = () => (
  <g>
    <path d="M -95 0 L -95 -90 L 0 -125 L 95 -90 L 95 0 Z" fill="#8E979D" stroke={ink} strokeWidth={sw} strokeLinejoin="round" />
    <path d="M -95 -90 L 0 -125 L 95 -90" stroke="#5F6A70" strokeWidth={8} fill="none" />
    {[-60, -15, 30].map((x) => (
      <g key={x}>
        <rect x={x} y={-62} width={34} height={62} fill="#5F6A70" stroke={ink} strokeWidth={3} />
        {[0, 1, 2, 3, 4].map((k) => <line key={k} x1={x} x2={x + 34} y1={-52 + k * 11} y2={-52 + k * 11} stroke="rgba(0,0,0,0.3)" strokeWidth={2} />)}
      </g>
    ))}
    <rect x={70} y={-22} width={22} height={18} fill="#C9A86A" stroke={ink} strokeWidth={2} />
    <rect x={70} y={-4} width={22} height={4} fill="#7A5A32" />
  </g>
);

/** Factory with a saw-tooth roof and a chimney. */
export const Factory: React.FC<{smoke?: number}> = ({smoke = 0}) => (
  <g>
    <rect x={55} y={-150} width={20} height={150} fill="#7E2E1D" stroke={ink} strokeWidth={sw} />
    {smoke > 0 && [0, 1, 2].map((k) => (
      <circle key={k} cx={65 + k * 12} cy={-165 - k * 18 - smoke * 10} r={10 + k * 4} fill="rgba(200,200,200,0.35)" />
    ))}
    <path d="M -95 0 L -95 -70 L -65 -100 L -65 -70 L -35 -100 L -35 -70 L -5 -100 L -5 -70 L 25 -100 L 25 -70 L 95 -70 L 95 0 Z"
      fill="#B98A5E" stroke={ink} strokeWidth={sw} strokeLinejoin="round" />
    {[-80, -50, -20, 10, 40, 70].map((x) => <rect key={x} x={x} y={-52} width={16} height={22} fill="#F3D49A" stroke={ink} strokeWidth={2} />)}
    <rect x={-20} y={-24} width={40} height={24} fill="#5E5A52" stroke={ink} strokeWidth={3} />
  </g>
);

/** Modern tractor unit hauling a 40-ft box (faces right). */
export const TruckModern: React.FC<{spin?: number; color?: string}> = ({spin = 0, color = '#2E5E7E'}) => {
  const wheel = (x: number) => (
    <g key={x} transform={`translate(${x},-11) rotate(${spin})`}>
      <circle r={11} fill="#222" stroke={ink} strokeWidth={2} />
      <line x1={-6} x2={6} stroke="#888" strokeWidth={3} />
    </g>
  );
  return (
    <g>
      <rect x={-100} y={-24} width={145} height={8} fill="#3B3B3B" />
      <g transform="translate(-100,-24)"><Container ft={40} k={3.6} color={color} stroke={2} /></g>
      <path d="M 50 -16 L 50 -66 L 80 -66 L 96 -42 L 98 -16 Z" fill="#E9E4D8" stroke={ink} strokeWidth={3} strokeLinejoin="round" />
      <path d="M 70 -62 L 80 -62 L 92 -44 L 70 -44 Z" fill="#9CC3D3" stroke={ink} strokeWidth={2} />
      {[-88, -64, 30, 62, 86].map(wheel)}
    </g>
  );
};

/** Store shelf: stocked items with gaps (empty = 0..1 share of missing items). */
export const StoreShelf: React.FC<{empty?: number}> = ({empty = 0}) => (
  <g>
    <rect x={-90} y={-150} width={180} height={150} fill="#E9E1CC" stroke={ink} strokeWidth={sw} />
    {[-110, -70, -30].map((y, r) => (
      <g key={y}>
        <rect x={-86} y={y} width={172} height={6} fill="#8E7B5A" />
        {Array.from({length: 8}).map((_, i) => {
          const gone = ((i * 3 + r * 5) % 8) / 8 < empty;
          return gone ? null : (
            <rect key={i} x={-82 + i * 21} y={y - 30} width={17} height={30} rx={2}
              fill={['#B5532E', '#2E5E7E', '#3F6B4A', '#C9822B'][(i + r) % 4]} stroke={ink} strokeWidth={1.5} />
          );
        })}
      </g>
    ))}
    <rect x={-90} y={-14} width={180} height={14} fill="#B9A57E" stroke={ink} strokeWidth={2} />
  </g>
);

/** Delay badge: a small clock with a red rim. */
export const DelayClock: React.FC<{s?: number; t?: number}> = ({s = 1, t = 0}) => (
  <g transform={`scale(${s})`}>
    <circle r={30} fill={C.paper} stroke={C.red} strokeWidth={7} />
    <line x1={0} y1={0} x2={0} y2={-18} stroke={ink} strokeWidth={4} strokeLinecap="round" transform={`rotate(${t * 360})`} />
    <line x1={0} y1={0} x2={12} y2={0} stroke={ink} strokeWidth={4} strokeLinecap="round" transform={`rotate(${t * 30})`} />
  </g>
);
