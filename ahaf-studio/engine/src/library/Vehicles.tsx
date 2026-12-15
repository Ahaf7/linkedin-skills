// Vehicles drawn from period references (side views). Origin = waterline / ground at the stern or rear.
import React from 'react';
import {C} from '../theme';
import {Container, CottonBale, boxColor} from './Objects';
import {EG_GREEN as EG} from './Canal';

const ink = C.ink;

const Wheel: React.FC<{x: number; r?: number; spin?: number}> = ({x, r = 34, spin = 0}) => (
  <g transform={`translate(${x},${-r})`}>
    <circle r={r} fill="#2A2A28" stroke={ink} strokeWidth={5} />
    <circle r={r * 0.45} fill="#8E8A80" stroke={ink} strokeWidth={4} />
    {[0, 60, 120].map((a) => (
      <line key={a} x1={0} y1={0} x2={Math.cos(((a + spin) * Math.PI) / 180) * r * 0.42} y2={Math.sin(((a + spin) * Math.PI) / 180) * r * 0.42}
        stroke={ink} strokeWidth={3} />
    ))}
  </g>
);

/** 1930s cab-behind-engine tractor with a flatbed of cotton bales (McLean hauled cotton, 1937). Faces right. */
export const Truck1930s: React.FC<{spin?: number; bales?: number; color?: string}> = ({spin = 0, bales = 6, color = '#5B2E2A'}) => (
  <g>
    {/* flatbed trailer */}
    <rect x={0} y={-96} width={430} height={22} fill="#6B5843" stroke={ink} strokeWidth={5} />
    {Array.from({length: bales}).map((_, i) => (
      <g key={i} transform={`translate(${46 + (i % 4) * 92},${-96 - Math.floor(i / 4) * 54})`}><CottonBale s={1.05} /></g>
    ))}
    <Wheel x={70} spin={spin} /><Wheel x={145} spin={spin} />
    {/* cab and hood */}
    <path d="M 430 -74 L 430 -200 Q 432 -214 446 -214 L 520 -214 Q 532 -214 534 -200 L 544 -140 L 640 -136 Q 668 -134 672 -110 L 676 -74 Z"
      fill={color} stroke={ink} strokeWidth={6} strokeLinejoin="round" />
    <rect x={452} y={-198} width={64} height={52} rx={6} fill="#C9D6D8" stroke={ink} strokeWidth={5} />
    {/* rounded fenders */}
    <path d="M 552 -74 Q 562 -124 612 -124 Q 662 -124 672 -74" fill={color} stroke={ink} strokeWidth={6} />
    <circle cx={672} cy={-128} r={12} fill={C.amberSoft} stroke={ink} strokeWidth={4} />
    <rect x={664} y={-138} width={10} height={60} fill="#8C8F8A" stroke={ink} strokeWidth={3} />
    <Wheel x={612} spin={spin} /><Wheel x={470} spin={spin} />
  </g>
);

/** Truck trailer as two parts that can separate: the body (box) and the chassis (wheels). Faces right. */
export const TrailerBody: React.FC<{k?: number}> = ({k = 11}) => <Container ft={35} k={k} kind="aluminum" />;
export const Chassis: React.FC<{k?: number; spin?: number}> = ({k = 11, spin = 0}) => (
  <g>
    <rect x={0} y={-40} width={35 * k} height={16} fill="#3B3D3E" stroke={ink} strokeWidth={5} />
    <Wheel x={40} r={30} spin={spin} /><Wheel x={104} r={30} spin={spin} />
    <rect x={35 * k - 40} y={-40} width={10} height={40} fill="#3B3D3E" stroke={ink} strokeWidth={4} />
  </g>
);

/**
 * Ideal-X: the converted T2 tanker (ex Potrero Hills) that sailed Newark → Houston on 26 April 1956.
 * Drawn from the T2-SE-A1 profile (Levinson ch.1; TR News 246; Wikipedia "SS Ideal X"): low black hull with a
 * red boot-topping, cruiser stern, raised forecastle and raked stem; white midship house forward of amidships
 * (three tiers and a mast); aft house with lifeboats and a tall funnel; a steel spar deck on posts above the
 * tank deck carrying one tier of 33–35 ft trailer bodies fore and aft of the bridge. To scale: 1u = 1% of length
 * (about 5.2 ft). Origin = stern waterline; bow on the right.
 */
export const ShipIdealX: React.FC<{L?: number; boxes?: number; showBoxes?: number}> = ({L = 900, showBoxes = 1}) => {
  const u = L / 100;
  const id = React.useId().replace(/[^a-zA-Z0-9]/g, '');
  const X = (v: number) => v * u;
  const hull = `M ${X(1.2)} ${X(-5.4)} L ${X(86)} ${X(-4.5)} L ${X(86)} ${X(-7.4)} L ${X(98.6)} ${X(-8.2)} `
    + `C ${X(100.4)} ${X(-8.1)} ${X(101)} ${X(-6.2)} ${X(100.1)} ${X(-3)} C ${X(99.2)} ${X(0.2)} ${X(97)} ${X(2.6)} ${X(93)} ${X(3.6)} `
    + `L ${X(6)} ${X(3.6)} C ${X(2)} ${X(3.6)} ${X(-0.5)} ${X(0.2)} ${X(-0.4)} ${X(-2)} C ${X(-0.4)} ${X(-4.2)} ${X(0.2)} ${X(-5.2)} ${X(1.2)} ${X(-5.4)} Z`;
  const white = '#EEEAE0', whiteShade = '#C9C3B5', win = '#2B3440', hullC = '#23272C';
  const sw = Math.max(2, u * 0.32);
  const k = u / 5.2; // px per foot
  const boxL = 35 * k + u * 0.35;
  const row = (x0: number, x1: number, key: string) => {
    const n = Math.floor((X(x1) - X(x0)) / boxL);
    return Array.from({length: n}).map((_, i) => (
      <g key={key + i} transform={`translate(${X(x0) + i * boxL},${X(-7.3)})`} opacity={i / n < showBoxes ? 1 : 0}>
        <Container ft={35} k={k} kind="aluminum" stroke={Math.max(1.2, u * 0.18)} />
      </g>
    ));
  };
  const house = (x0: number, x1: number, y0: number, y1: number, windows: number, kind: 'port' | 'win') => (
    <g>
      <rect x={X(x0)} y={X(y1)} width={X(x1 - x0)} height={X(y0 - y1)} fill={white} stroke={ink} strokeWidth={sw} strokeLinejoin="round" />
      <rect x={X(x0)} y={X(y0) - X(0.5)} width={X(x1 - x0)} height={X(0.5)} fill={whiteShade} />
      {Array.from({length: windows}).map((_, i) => {
        const cx = X(x0) + ((i + 0.5) * X(x1 - x0)) / windows, cy = X((y0 + y1) / 2);
        return kind === 'port'
          ? <circle key={i} cx={cx} cy={cy} r={X(0.32)} fill={win} />
          : <rect key={i} x={cx - X(0.35)} y={cy - X(0.45)} width={X(0.7)} height={X(0.8)} fill={win} />;
      })}
    </g>
  );
  const mast = (x: number, y0: number, y1: number) => (
    <g stroke={ink} strokeLinecap="round">
      <line x1={X(x)} y1={X(y0)} x2={X(x)} y2={X(y1)} strokeWidth={sw * 1.3} />
      <line x1={X(x - 1.4)} y1={X(y1 + 2)} x2={X(x + 1.4)} y2={X(y1 + 2)} strokeWidth={sw} />
    </g>
  );
  return (
    <g>
      <defs><clipPath id={`hull${id}`}><path d={hull} /></clipPath></defs>
      {/* masts and stays behind the houses */}
      {mast(87.6, -7.4, -18)}
      {mast(61.5, -12.6, -21)}
      <path d={`M ${X(61.5)} ${X(-21)} L ${X(99)} ${X(-8.4)} M ${X(61.5)} ${X(-21)} L ${X(87.6)} ${X(-18)} M ${X(8)} ${X(-17)} L ${X(61.5)} ${X(-21)}`}
        stroke={ink} strokeWidth={Math.max(1, u * 0.1)} opacity={0.5} fill="none" />
      {/* spar deck: steel platform on posts above the tank deck */}
      {[17, 21, 25, 29, 33, 37, 41, 45, 49, 53, 69, 73, 77, 81].map((x) => (
        <line key={x} x1={X(x)} y1={X(-5)} x2={X(x)} y2={X(-7.2)} stroke={ink} strokeWidth={sw} />
      ))}
      <rect x={X(15.2)} y={X(-7.4)} width={X(40)} height={X(0.5)} fill="#3B3F44" stroke={ink} strokeWidth={sw * 0.6} />
      <rect x={X(67)} y={X(-7.4)} width={X(18.6)} height={X(0.5)} fill="#3B3F44" stroke={ink} strokeWidth={sw * 0.6} />
      {row(15.6, 55.2, 'a')}
      {row(67.4, 85.6, 'b')}
      {/* hull with boot-topping, sheer line and rail */}
      <path d={hull} fill={hullC} stroke={ink} strokeWidth={sw * 1.4} strokeLinejoin="round" />
      <g clipPath={`url(#hull${id})`}>
        <rect x={X(-2)} y={X(-0.4)} width={X(105)} height={X(5)} fill={C.rustDark} />
        <path d={`M ${X(1)} ${X(-4.6)} L ${X(86)} ${X(-3.8)}`} stroke="rgba(255,255,255,0.12)" strokeWidth={X(0.35)} />
      </g>
      <path d={`M ${X(1.2)} ${X(-5.4)} L ${X(86)} ${X(-4.5)} M ${X(86)} ${X(-7.4)} L ${X(98.6)} ${X(-8.2)}`} stroke="#9AA0A6" strokeWidth={Math.max(1, u * 0.14)} opacity={0.8} />
      {/* aft house, lifeboats, funnel */}
      {house(1.4, 15.4, -5.3, -9.4, 8, 'port')}
      {house(3, 13.4, -9.4, -11.6, 5, 'port')}
      {[4.2, 10.2].map((x) => (
        <g key={x}>
          <path d={`M ${X(x)} ${X(-12.6)} L ${X(x + 2.8)} ${X(-12.6)} Q ${X(x + 2.6)} ${X(-11.7)} ${X(x + 1.4)} ${X(-11.7)} Q ${X(x + 0.2)} ${X(-11.7)} ${X(x)} ${X(-12.6)} Z`}
            fill={white} stroke={ink} strokeWidth={sw * 0.8} />
          <path d={`M ${X(x - 0.2)} ${X(-11.6)} q ${X(0)} ${X(-1.8)} ${X(0.8)} ${X(-1.9)} M ${X(x + 3)} ${X(-11.6)} q 0 ${X(-1.8)} ${X(-0.8)} ${X(-1.9)}`}
            stroke={ink} strokeWidth={sw * 0.7} fill="none" />
        </g>
      ))}
      <path d={`M ${X(6.4)} ${X(-11.6)} L ${X(5.8)} ${X(-18.4)} L ${X(10.2)} ${X(-18.4)} L ${X(10.8)} ${X(-11.6)} Z`} fill="#2C2C2C" stroke={ink} strokeWidth={sw} strokeLinejoin="round" />
      <path d={`M ${X(6.05)} ${X(-15.6)} L ${X(10.45)} ${X(-15.6)} L ${X(10.35)} ${X(-14.4)} L ${X(6.15)} ${X(-14.4)} Z`} fill="#D9D2C2" />
      {/* midship house: deckhouse, bridge with wings, wheelhouse */}
      {house(56, 66, -4.6, -8.6, 7, 'port')}
      {house(57.4, 65, -8.6, -10.8, 6, 'win')}
      <line x1={X(55.6)} x2={X(66.6)} y1={X(-10.8)} y2={X(-10.8)} stroke={ink} strokeWidth={sw * 1.4} strokeLinecap="round" />
      {house(59, 64, -10.8, -12.6, 4, 'win')}
      {/* forecastle bulwark and anchor */}
      <circle cx={X(97.2)} cy={X(-5.8)} r={X(0.45)} fill="#9AA0A6" />
    </g>
  );
};

/** A modern post-Panamax container ship, bow on the right. Origin = stern waterline. */
export const ShipModern: React.FC<{L?: number; tiers?: number; seed?: string; reveal?: number}> = ({L = 1600, tiers = 6, seed = 'ship', reveal = 1}) => {
  const u = L / 100;
  const k = u * 0.36; // px per foot (40-ft box ~ 14.4u)
  const bays = 5;
  return (
    <g>
      <path d={`M 0 ${-9 * u} L ${3 * u} ${3 * u} L ${90 * u} ${3 * u} Q ${100 * u} ${1 * u} ${102 * u} ${-11 * u} L 0 ${-9 * u} Z`}
        fill="#203A4C" stroke={ink} strokeWidth={6} strokeLinejoin="round" />
      <path d={`M ${1 * u} ${-1 * u} L ${97 * u} ${-1 * u}`} stroke={C.rustDark} strokeWidth={u * 1.6} />
      {/* bridge tower near the stern */}
      <rect x={8 * u} y={-31 * u} width={8 * u} height={22 * u} fill="#F2EEE4" stroke={ink} strokeWidth={5} />
      {[-28, -24, -20, -16].map((y) => <line key={y} x1={9 * u} x2={15 * u} y1={y * u} y2={y * u} stroke={ink} strokeWidth={3} opacity={0.6} />)}
      <rect x={3 * u} y={-23 * u} width={4 * u} height={14 * u} fill="#3B3B3B" stroke={ink} strokeWidth={4} />
      {/* container stacks */}
      {Array.from({length: bays}).map((_, b) =>
        Array.from({length: tiers}).map((__, t) => {
          const x0 = 18 * u + b * 15.6 * u;
          const idx = b * tiers + t;
          const vis = idx / (bays * tiers) < reveal;
          return (
            <g key={`${b}-${t}`} transform={`translate(${x0},${-9 * u - t * 8.6 * k})`} opacity={vis ? 1 : 0}>
              <Container ft={40} k={k} color={boxColor(`${seed}${b}-${t}`)} stroke={2.5} />
            </g>
          );
        }))}
    </g>
  );
};

/** The Ever Given redrawn, side view (bow right). Origin = stern waterline. Documented traits only: ~400 m long,
 *  deep green hull, mixed containers up to ~9 tiers, twin-island layout. Name in AHAF lettering; no company mark. */
export const EverGivenSide: React.FC<{L?: number; seed?: string; reveal?: number; name?: boolean}> = ({L = 1000, seed = 'egs', reveal = 1, name = true}) => {
  const u = L / 100;
  const deck = (x: number) => -5.3 * u - (x / (100 * u)) * 1.2 * u;
  const bays: {x: number; n: number}[] = [];
  for (let x = 6 * u; x < 91 * u; x += 3.1 * u) {
    if (Math.abs(x + 1.5 * u - 66 * u) < 3.2 * u || Math.abs(x + 1.5 * u - 20 * u) < 2.6 * u) continue;
    const n = x > 84 * u ? 6 : x < 9 * u ? 7 : 9;
    bays.push({x, n});
  }
  const tierH = 0.65 * u;
  return (
    <g>
      <path d={`M ${0.6 * u} 0 L 0 ${-5.3 * u} L ${99 * u} ${-6.6 * u} L ${100.4 * u} ${-6.7 * u} Q ${99 * u} ${-2.5 * u} ${96.6 * u} 0 Z`}
        fill={EG} stroke={ink} strokeWidth={Math.max(2, u * 0.35)} strokeLinejoin="round" />
      <path d={`M ${0.6 * u} ${-0.45 * u} L ${97 * u} ${-0.45 * u}`} stroke="#8C2A22" strokeWidth={u * 0.9} />
      <path d={`M ${0.3 * u} ${-4.6 * u} L ${99.5 * u} ${-5.9 * u}`} stroke="rgba(255,255,255,0.14)" strokeWidth={u * 0.3} />
      {name && <text x={89 * u} y={-3 * u} fill="#F2EEE4" fontFamily="AHAF Inter" fontWeight={800} fontSize={1.35 * u} letterSpacing={u * 0.12}
        textAnchor="middle">EVER GIVEN</text>}
      {bays.map((b, i) => Array.from({length: b.n}).map((_, t) => {
        const vis = (i * 9 + t) / (bays.length * 9) < reveal;
        return vis ? (
          <rect key={`${i}-${t}`} x={b.x} y={deck(b.x) - (t + 1) * tierH} width={3 * u} height={tierH}
            fill={t % 3 === 0 || (i + t) % 4 === 0 ? '#2F7A55' : boxColor(`${seed}${i}-${t}`)} stroke={ink} strokeWidth={Math.max(0.6, u * 0.08)} />
        ) : null;
      }))}
      {/* aft island: engine casing and funnel */}
      <rect x={18.6 * u} y={deck(20 * u) - 8.4 * u} width={2.8 * u} height={8.4 * u} fill="#2C5B44" stroke={ink} strokeWidth={Math.max(1, u * 0.2)} />
      <rect x={18.9 * u} y={deck(20 * u) - 9.2 * u} width={2.2 * u} height={0.9 * u} fill="#141414" />
      {/* forward island: deckhouse with the bridge on top */}
      <rect x={64.6 * u} y={deck(66 * u) - 10.5 * u} width={2.8 * u} height={10.5 * u} fill="#F2EEE4" stroke={ink} strokeWidth={Math.max(1, u * 0.2)} />
      <rect x={63.6 * u} y={deck(66 * u) - 11.6 * u} width={4.8 * u} height={1.3 * u} fill="#F7F4EC" stroke={ink} strokeWidth={Math.max(1, u * 0.2)} />
      <rect x={63.9 * u} y={deck(66 * u) - 11.2 * u} width={4.2 * u} height={0.45 * u} fill="#24323C" />
      {[0, 1, 2, 3, 4, 5].map((k) => <line key={k} x1={65 * u} x2={67 * u} y1={deck(66 * u) - (2 + k * 1.4) * u} y2={deck(66 * u) - (2 + k * 1.4) * u}
        stroke="#7E8A90" strokeWidth={Math.max(0.8, u * 0.15)} />)}
      <line x1={66 * u} x2={66 * u} y1={deck(66 * u) - 11.6 * u} y2={deck(66 * u) - 14 * u} stroke={ink} strokeWidth={Math.max(1, u * 0.18)} />
    </g>
  );
};
