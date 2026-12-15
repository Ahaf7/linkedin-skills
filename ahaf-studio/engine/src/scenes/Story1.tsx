// Scenes s01–s04: hook, the old way of loading, McLean's memory, the question.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C} from '../theme';
import {draw, easeIn, easeOut, fadeIn, keys, pop, tw} from '../lib/anim';
import {Label, Svg} from '../library/Stage';
import {HarborSky, HullWall, Pier} from '../library/Harbor';
import {CAST, POSES, posesAt, Figure, walk} from '../library/Figure';
import {Barrel, ClockFace, Container, CottonBale, Crate, Sack} from '../library/Objects';
import {Chassis, ShipModern, TrailerBody, Truck1930s} from '../library/Vehicles';
import {at, cam, SceneProps} from './types';

// ------------------------------------------------------------------ s01 hook
export const ObjectReveal: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const WL = 1240; // waterline
  const shipX = -260, u = 15, k = 5.4;
  const hx = shipX + 18 * u + 2 * 15.6 * u, hb = WL - 9 * u - 6 * 8.6 * k; // hero box bottom-left
  const hc = [hx + 20 * k, hb - 23];
  const drop = keys(f, [[0, -760], [9, 0], [12, -16], [15, 0]], easeIn);
  const c1 = at(p, 1), c2 = at(p, 2), c3 = at(p, 3);
  const z = keys(f, [[0, 2.5], [c1, 2.5], [c1 + 42, 0.92], [p.dur, 0.86]]);
  const fx = keys(f, [[c1, hc[0]], [c1 + 42, 540]]), fy = keys(f, [[c1, hc[1]], [c1 + 42, 1010]]);
  const spreaderUp = tw(f, [18, 40], [0, -900], easeIn);
  const dim = tw(f, [c2, c2 + 10], [0, 0.5]);
  const ghost = tw(f, [c3, c3 + 12], [0, 1]);
  return (
    <AbsoluteFill style={{background: C.sky3}}>
      <Svg>
        <defs>
          <linearGradient id="sky01" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor={C.sky3} /><stop offset="0.55" stopColor={C.sky2} /><stop offset="1" stopColor={C.sky1} />
          </linearGradient>
          <linearGradient id="sea01" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0" stopColor={C.sea} /><stop offset="1" stopColor={C.seaDeep} />
          </linearGradient>
        </defs>
        <g transform={cam(z, fx, fy)}>
          <rect x={-3000} y={-3000} width={7000} height={3000 + WL} fill="url(#sky01)" />
          <circle cx={830} cy={WL - 70} r={120} fill="#FCE2A6" opacity={0.9} />
          {/* distant gantry cranes */}
          {[1180, 1330].map((x) => (
            <g key={x} stroke={C.noir} strokeWidth={10} fill="none" opacity={0.75}>
              <path d={`M ${x} ${WL} L ${x} ${WL - 300} M ${x + 70} ${WL} L ${x + 70} ${WL - 300} M ${x - 160} ${WL - 300} L ${x + 120} ${WL - 300}`} />
            </g>
          ))}
          <rect x={-3000} y={WL} width={7000} height={3000} fill="url(#sea01)" />
          {Array.from({length: 10}).map((_, i) => (
            <path key={i} d={Array.from({length: 26}).map((__, j) => `M ${-1600 + j * 180 + ((f * (1.4 + i * 0.2)) % 180)} ${WL + 26 + i * i * 12} q 22 -8 44 0`).join(' ')}
              stroke="rgba(255,255,255,0.25)" strokeWidth={3 + i * 0.5} fill="none" strokeLinecap="round" />
          ))}
          <g transform={`translate(${shipX},${WL})`}><ShipModern L={1500} tiers={6} seed="hook" /></g>
          <rect x={-3000} y={-3000} width={7000} height={7000} fill="#000" opacity={dim} />
          {/* hero box with spreader and cables */}
          <g transform={`translate(${hx},${hb + drop})`}>
            <g opacity={1 - ghost * 0.85}><Container ft={40} k={k} color={C.rust} stroke={3} /></g>
            <rect x={-4} y={-50} width={40 * k + 8} height={50} fill="none" stroke={C.amber} strokeWidth={4}
              strokeDasharray="14 10" opacity={Math.max(dim * 2, ghost)} />
            <g transform={`translate(0,${spreaderUp})`}>
              <rect x={-6} y={-58} width={40 * k + 12} height={9} fill="#2B2B2B" stroke={C.ink} strokeWidth={2} />
              <line x1={30} y1={-58} x2={60} y2={-2000} stroke="#2B2B2B" strokeWidth={3} />
              <line x1={40 * k - 30} y1={-58} x2={40 * k - 60} y2={-2000} stroke="#2B2B2B" strokeWidth={3} />
            </g>
          </g>
        </g>
      </Svg>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s02 old port
export const CrowdLabor: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const panX = tw(f, [0, p.dur], [10, -50]);
  const z = tw(f, [0, p.dur], [1.0, 1.06]);
  const loads = [<Sack key="s" s={0.95} />, <Barrel key="b" s={0.8} />, <Crate key="c" s={0.95} />, <Sack key="s2" s={0.95} />];
  const outfits = [CAST.dockworker, CAST.dockworker2, CAST.dockworker3, CAST.dockworker];
  const swing = Math.sin(f / 18) * 6;
  return (
    <AbsoluteFill>
      <Svg>
        <HarborSky horizon={1300} mood="day" pan={panX} id="s02" />
        <g transform={`translate(${540 + panX},960) scale(${z}) translate(-540,-960)`}>
          <HullWall x={700} y={520} w={640} h={820} ports={[0.3, 0.72]} />
          {/* derrick with swinging cargo net */}
          <line x1={960} y1={520} x2={600} y2={250} stroke={C.ink} strokeWidth={14} strokeLinecap="round" />
          <g transform={`rotate(${swing} 600 250)`}>
            <line x1={600} y1={250} x2={600} y2={600} stroke={C.ink} strokeWidth={4} />
            <path d="M 540 600 L 660 600 L 640 700 L 560 700 Z" fill="none" stroke={C.ink} strokeWidth={4} />
            <g transform="translate(578,698)"><Crate s={0.55} /></g><g transform="translate(624,698)"><Sack s={0.55} /></g>
            <path d="M 540 600 L 600 560 L 660 600" fill="none" stroke={C.ink} strokeWidth={4} />
          </g>
          <Pier x={-200} y={1320} w={1560} bollard={640} />
          {/* gangway */}
          <line x1={-120} y1={1330} x2={720} y2={760} stroke={C.ink} strokeWidth={16} strokeLinecap="round" />
          <line x1={-120} y1={1290} x2={720} y2={720} stroke={C.ink} strokeWidth={4} opacity={0.6} />
          {/* workers carrying loads up the gangway */}
          {[0, 1, 2, 3].map((i) => {
            const t = (f / 170 + i * 0.25) % 1;
            const x = -120 + 840 * t, y = 1330 - 570 * t;
            const o = Math.min(tw(t, [0, 0.06], [0, 1]), tw(t, [0.9, 0.98], [1, 0]));
            return (
              <g key={i} opacity={o}>
                <Figure f={f} x={x} y={y - 8} scale={0.95} seed={`dw${i}`} outfit={outfits[i]} expr={i % 2 ? 'tired' : 'determined'}
                  pose={walk(t * 7 + i * 0.3, {...POSES.carryShoulder, lean: 16, head: 10})} hold={<g transform="translate(-6,10)">{loads[i]}</g>} />
              </g>
            );
          })}
          {/* goods waiting on the pier */}
          <g transform="translate(150,1420)"><Barrel /></g><g transform="translate(240,1420)"><Crate /></g>
          <g transform="translate(330,1420)"><Sack /></g><g transform="translate(200,1360)"><Sack s={0.8} /></g>
          <g transform="translate(420,1420)"><Crate w={90} h={70} /></g><g transform="translate(520,1420)"><Barrel s={0.9} /></g>
        </g>
      </Svg>
      <Label text="خمسينيات القرن العشرين" x={540} y={170} f={f} at={6} size={50} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s03 McLean waits (his own account)
export const CharacterMemory: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const z = tw(f, [0, p.dur], [1.0, 1.12]);
  const pose = posesAt(f, [[0, POSES.relaxed], [c1, POSES.relaxed], [c1 + 10, POSES.watch], [c2 - 4, POSES.watch], [c2 + 8, POSES.sigh]]);
  const expr = f < c1 ? 'neutral' : f < c2 ? 'worried' : 'tired';
  const dusk = tw(f, [c1, p.dur], [0, 0.38]);
  const lift = tw(f, [c2 + 4, p.dur], [0, -520], easeOut);
  return (
    <AbsoluteFill>
      <Svg>
        <HarborSky horizon={1180} mood="dusk" id="s03" />
        <g transform={`translate(540,960) scale(${z}) translate(-560,-940)`}>
          <HullWall x={560} y={260} w={720} h={930} ports={[0.36, 0.78]} />
          {/* hook lifting one bale at a time */}
          <line x1={330} y1={-400} x2={330} y2={1010 + lift - 64} stroke={C.ink} strokeWidth={4} opacity={fadeIn(f, c2 - 6, 6)} />
          <g transform={`translate(330,${1010 + lift})`} opacity={fadeIn(f, c2 - 6, 6)}><CottonBale s={1.05} /></g>
          <Pier x={-300} y={1180} w={1700} />
          <g transform="translate(-60,1180)"><Truck1930s bales={f < c2 + 4 ? 7 : 6} /></g>
          <Figure f={f} x={790} y={1180} scale={1.15} facing={-1} seed="mc37" outfit={CAST.mclean1937} pose={pose} expr={expr} look={0.4} />
          <g transform={`translate(860,${430}) scale(${pop(f, c1, 10)})`}><ClockFace r={92} t={Math.max(0, f - c1) * 3} /></g>
        </g>
        <rect width={1080} height={1920} fill="#5A3A40" opacity={dusk} style={{mixBlendMode: 'multiply'}} />
      </Svg>
      <Label text="1937 — كما كان يروي" x={540} y={170} f={f} at={4} size={48} />
      <Label text="مالكوم ماكلين" x={720} y={640} f={f} at={at(p, 0) + 30} size={42} bg="rgba(14,22,32,0.8)" />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s04 the question
export const LiftIdea: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  // the arc a whole trailer body would travel: from its place on the chassis to the ship's deck
  const A = [270, 1022], B1 = [270, 600], B2 = [600, 260], E = [800, 330];
  const arc = `M ${A[0]} ${A[1]} C ${B1[0]} ${B1[1]}, ${B2[0]} ${B2[1]}, ${E[0]} ${E[1]}`;
  const tL = tw(f, [c2 + 8, c2 + 40], [0, 1], easeOut);
  const B = (t: number, a: number, b: number, c: number, d: number) => (1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * d;
  const bx = B(tL, A[0], B1[0], B2[0], E[0]) - A[0], by = B(tL, A[1], B1[1], B2[1], E[1]) - A[1];
  const z = tw(f, [0, p.dur], [1, 1.05]);
  return (
    <AbsoluteFill>
      <Svg>
        <HarborSky horizon={1150} mood="dusk" id="s04" />
        <g transform={`translate(540,960) scale(${z}) translate(-540,-960)`}>
          <HullWall x={600} y={420} w={620} h={730} ports={[0.4, 0.8]} />
          <Pier x={-300} y={1150} w={1700} />
          {/* trailer: chassis + cab, the body rides the arc */}
          <g transform="translate(60,1150)">
            <Chassis k={12} />
            <path d="M 440 -40 L 440 -150 L 520 -150 L 560 -96 L 560 -40 Z" fill="#7A3B30" stroke={C.ink} strokeWidth={6} strokeLinejoin="round" />
            <rect x={452} y={-138} width={50} height={40} rx={5} fill="#C9D6D8" stroke={C.ink} strokeWidth={4} />
          </g>
          <g transform={`translate(${60 + bx},${1110 + by}) rotate(${tw(tL, [0, 0.5], [0, -6])})`}>
            <TrailerBody k={12} />
          </g>
          {/* the old way: unload piece by piece, crossed out */}
          {[0, 1, 2].map((i) => (
            <g key={i} transform={`translate(${330 + i * 96},${1228}) scale(${pop(f, c1 + i * 5, 8) * 0.85})`}><CottonBale /></g>
          ))}
          <g opacity={fadeIn(f, c1 + 20, 5)} stroke={C.red} strokeWidth={12} strokeLinecap="round">
            <line x1={300} y1={1140} x2={600} y2={1250} /><line x1={600} y1={1140} x2={300} y2={1250} />
          </g>
          {/* the new way: lift the whole box */}
          <mask id="arcMask">
            <path d={arc} fill="none" stroke="#fff" strokeWidth={24} pathLength={1} strokeDasharray="1 1" strokeDashoffset={draw(f, c2, 14)} />
          </mask>
          <path d={arc} fill="none" stroke={C.glow} strokeWidth={8} strokeDasharray="18 14" mask="url(#arcMask)" />
          <path d={`M ${E[0]} ${E[1]} l -28 -4 m 28 4 l -12 -24`} stroke={C.glow} strokeWidth={8} strokeLinecap="round" fill="none" opacity={fadeIn(f, c2 + 14, 4)} />
          <Figure f={f} x={150} y={1330} scale={1.0} seed="mcq" outfit={CAST.mclean1937}
            pose={posesAt(f, [[0, POSES.stand], [8, POSES.think], [c2, POSES.think], [c2 + 10, POSES.point]])}
            expr={f < c2 ? 'thinking' : 'surprised'} />
          <text x={250} y={860} fontSize={130} fontFamily="AHAF Messiri" fontWeight={700} fill={C.glow}
            opacity={fadeIn(f, 4, 6) * (1 - fadeIn(f, c2, 6))} textAnchor="middle">؟</text>
        </g>
      </Svg>
      <Label text="السفينة" x={880} y={560} f={f} at={4} size={44} />
    </AbsoluteFill>
  );
};
