// Scenes s05–s08: the decisions, the 1956 voyage, the cost drop, the patents.
import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {getLength, getPointAtLength} from '@remotion/paths';
import {C, FONT} from '../theme';
import {draw, easeOut, fadeIn, keys, pop, tw} from '../lib/anim';
import {BlueprintBg, DateStamp, Label, NoirBg, Svg} from '../library/Stage';
import {CAST, POSES, posesAt, Figure} from '../library/Figure';
import {Paper, Seal, Stamp} from '../library/Objects';
import {ShipIdealX} from '../library/Vehicles';
import {lineD, Pin, RegionMap, ROUTE_NEWARK_HOUSTON, useRegion} from '../library/Maps';
import {at, endOf, SceneProps} from './types';

// ------------------------------------------------------------------ s05 1955: the company and the box
export const Blueprint: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 0) + 8, c2 = at(p, 1), c3 = at(p, 2), c4 = at(p, 3);
  if (f < c2) {
    return (
      <AbsoluteFill>
        <NoirBg />
        <DateStamp day="" year="1955" x={540} y={150} f={f} at={2} />
        <Svg>
          <rect x={120} y={1060} width={840} height={40} fill="#5A4632" stroke={C.ink} strokeWidth={6} />
          <rect x={150} y={1100} width={26} height={150} fill="#4A3828" stroke={C.ink} strokeWidth={5} />
          <rect x={904} y={1100} width={26} height={150} fill="#4A3828" stroke={C.ink} strokeWidth={5} />
          <g transform={`translate(600,920) scale(${pop(f, c1 - 6, 10)})`}>
            <Paper w={380} h={260} title="PAN-ATLANTIC" lines={4} rot={-4} />
          </g>
          <Figure f={f} x={300} y={1250} scale={1.2} seed="mc55" outfit={CAST.mclean1955}
            pose={posesAt(f, [[0, POSES.stand], [c1, POSES.stand], [c1 + 10, POSES.write]])} expr={f < c1 ? 'neutral' : 'determined'} />
        </Svg>
        <Label text="شراء شركة شحن بحري" x={540} y={640} f={f} at={c1} size={46} />
      </AbsoluteFill>
    );
  }
  const g = f - c2;
  const lift = tw(f, [c3, c3 + 14], [0, -90], easeOut);
  const stack = (i: number) => keys(f, [[c4 + i * 6, -500], [c4 + i * 6 + 10, 0]]);
  const BX = 160, BY = 800, k = 22; // 35 ft x 22 px = 770 px
  return (
    <AbsoluteFill>
      <BlueprintBg />
      <Svg>
        <g stroke="#EAF2FA" fill="none" strokeWidth={5} strokeLinejoin="round">
          {/* the box drawn on */}
          <rect x={BX} y={BY - 176 + lift} width={35 * k} height={176} pathLength={1} strokeDasharray="1 1" strokeDashoffset={draw(g, 2, 22)} />
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <line key={i} x1={BX + i * 110} x2={BX + i * 110} y1={BY - 176 + lift} y2={BY + lift} opacity={fadeIn(g, 18 + i, 4) * 0.6} />
          ))}
          {/* corner castings */}
          {[[0, 0], [35 * k - 22, 0], [0, 154], [35 * k - 22, 154]].map(([x, y], i) => (
            <rect key={i} x={BX + x} y={BY - 176 + y + lift} width={22} height={22} fill={C.amber} stroke="none" opacity={fadeIn(f, c4, 6)} />
          ))}
          {/* chassis + wheels it separates from */}
          <line x1={BX} x2={BX + 35 * k} y1={BY + 14} y2={BY + 14} strokeWidth={6} opacity={fadeIn(g, 10, 6)} />
          {[BX + 60, BX + 140, BX + 35 * k - 90].map((x) => <circle key={x} cx={x} cy={BY + 50} r={34} opacity={fadeIn(g, 12, 6)} />)}
          {/* dimension line */}
          <g opacity={fadeIn(g, 20, 6) * (f >= c4 ? 0 : 1)} transform={`translate(0,${lift})`}>
            <line x1={BX} x2={BX + 35 * k} y1={BY - 230} y2={BY - 230} strokeWidth={3} />
            <line x1={BX} x2={BX} y1={BY - 245} y2={BY - 215} strokeWidth={3} /><line x1={BX + 35 * k} x2={BX + 35 * k} y1={BY - 245} y2={BY - 215} strokeWidth={3} />
          </g>
          {/* stacking */}
          {[1, 2].map((i) => (
            <rect key={i} x={BX} y={BY - 176 * (i + 1) + lift + stack(i)} width={35 * k} height={176} opacity={f >= c4 ? 1 : 0} />
          ))}
        </g>
        <text x={540} y={BY - 250 + lift} textAnchor="middle" fontFamily={FONT.latin} fontWeight={700} fontSize={40} fill="#EAF2FA" opacity={fadeIn(g, 20, 6) * (f >= c4 ? 0 : 1)}>35 ft</text>
        {f >= c3 && f < c4 + 4 && (
          <path d={`M 950 ${BY + 20} l 0 -110 m -22 22 l 22 -22 l 22 22`} stroke={C.amber} strokeWidth={8} fill="none" strokeLinecap="round" opacity={fadeIn(f, c3, 4)} />
        )}
        <Figure f={f} x={190} y={1235} scale={0.85} seed="eng" outfit={CAST.engineer} pose={POSES.write} expr="thinking" ink="#0F1720" />
      </Svg>
      <Label text="المهندس كيث تانتلينغر" x={640} y={1060} f={g} at={6} size={40} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s06 26 April 1956: Newark to Houston
export const MapRoute: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c2 = at(p, 1), c3 = at(p, 2);
  const proj = useRegion([[-98.5, 23.0], [-70.5, 42.2]], [[30, 250], [1050, 1250]]);
  if (f < c2) {
    const g = f;
    return (
      <AbsoluteFill style={{background: `linear-gradient(180deg, #9FB6BE 0%, #E9DCC0 62%)`}}>
        <Svg>
          <rect x={0} y={1060} width={1080} height={900} fill={C.sea} />
          {Array.from({length: 7}).map((_, i) => (
            <path key={i} d={Array.from({length: 10}).map((__, j) => `M ${j * 160 - ((g * 3 + i * 40) % 160)} ${1090 + i * 34} q 20 -8 40 0`).join(' ')}
              stroke="rgba(255,255,255,0.3)" strokeWidth={3} fill="none" />
          ))}
          <g transform={`translate(${tw(g, [0, 80], [40, 90])},1080)`}><ShipIdealX L={1000} /></g>
        </Svg>
        <DateStamp day="26 أبريل" year="1956" x={540} y={170} f={g} at={0} />
        <Label text="Ideal-X" latin x={540} y={560} f={g} at={8} size={60} />
        <Label text="ناقلة نفط محوّلة" x={540} y={670} f={g} at={14} size={42} />
      </AbsoluteFill>
    );
  }
  const g = f - c2;
  const d = lineD(proj, ROUTE_NEWARK_HOUSTON);
  const len = getLength(d);
  const t = tw(g, [4, Math.max(40, (p.dur - c2) * 0.7)], [0, 1]);
  const pt = getPointAtLength(d, Math.max(0.01, len * t)) ?? {x: 0, y: 0};
  const nw = proj([-74.13, 40.69])!, hu = proj([-95.27, 29.73])!;
  const n58 = Math.round(tw(f, [c3, c3 + 24], [0, 58]));
  return (
    <AbsoluteFill style={{background: '#9DBCC4'}}>
      <Svg>
        <RegionMap proj={proj} />
        <path d={d} fill="none" stroke={C.rust} strokeWidth={8} strokeLinecap="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - t} />
        <Pin x={nw[0]} y={nw[1]} label="نيوآرك" side={-1} />
        <Pin x={hu[0]} y={hu[1]} label="هيوستن" side={1} o={fadeIn(g, 30, 8)} />
        <g transform={`translate(${pt.x},${pt.y})`}><circle r={20} fill={C.amber} stroke={C.ink} strokeWidth={5} /></g>
        {f >= c3 && (
          <g transform="translate(90,420)" opacity={fadeIn(f, c3, 6)}>
            <rect x={-20} y={-150} width={420} height={330} rx={16} fill="rgba(14,22,32,0.88)" />
            <text x={190} y={-70} textAnchor="middle" fontFamily={FONT.latin} fontWeight={900} fontSize={110} fill={C.amber}>{n58}</text>
            {Array.from({length: 58}).map((_, i) => (
              <rect key={i} x={6 + (i % 10) * 38} y={-6 + Math.floor(i / 10) * 26} width={32} height={18} rx={2}
                fill={i < n58 ? C.aluminum : 'rgba(255,255,255,0.1)'} stroke={C.ink} strokeWidth={1.5} />
            ))}
          </g>
        )}
      </Svg>
      <Label text="مسار تقريبي للرحلة" x={540} y={150} f={g} at={2} size={38} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s07 cost per ton
export const BarCompare: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = Math.round(at(p, 0) + (endOf(p, 0) - at(p, 0)) * 0.55), c2 = at(p, 1), c3 = at(p, 2);
  const base = 1120, max = 640;
  const h1 = tw(f, [at(p, 0) + 4, c1 + 6], [0, max], easeOut);
  const h2 = tw(f, [c3, c3 + 12], [0, (max * 0.158) / 5.83], easeOut);
  return (
    <AbsoluteFill>
      <NoirBg />
      <div style={{position: 'absolute', top: 150, width: '100%', textAlign: 'center', direction: 'rtl', fontFamily: FONT.display,
        fontWeight: 700, fontSize: 60, color: C.paper, opacity: fadeIn(f, 2, 8)}}>كلفة تحميل الطن الواحد</div>
      <div style={{position: 'absolute', top: 240, width: '100%', textAlign: 'center', fontFamily: FONT.latin, fontWeight: 700,
        fontSize: 40, color: C.amber, opacity: fadeIn(f, 6, 8)}}>1956</div>
      <Svg>
        <line x1={120} x2={960} y1={base} y2={base} stroke={C.paper} strokeWidth={5} opacity={0.7} />
        <rect x={200} y={base - h1} width={260} height={h1} fill={C.rust} stroke={C.ink} strokeWidth={4} />
        <text x={330} y={base - h1 - 30} textAnchor="middle" fontFamily={FONT.latin} fontWeight={900} fontSize={84} fill={C.paper} opacity={fadeIn(f, c1, 6)}>$5.83</text>
        <rect x={620} y={base - h2} width={260} height={Math.max(h2, f >= c3 ? 6 : 0)} fill={C.amber} stroke={C.ink} strokeWidth={3} />
        <text x={750} y={base - 60} textAnchor="middle" fontFamily={FONT.latin} fontWeight={900} fontSize={84} fill={C.amber}
          style={{scale: String(pop(f, c3, 10)), transformOrigin: '750px 1040px'}}>$0.158</text>
        <text x={330} y={base + 70} textAnchor="middle" fontFamily={FONT.display} fontWeight={700} fontSize={46} fill={C.paper} direction="rtl">تحميل تقليدي</text>
        <text x={750} y={base + 70} textAnchor="middle" fontFamily={FONT.latin} fontWeight={800} fontSize={46} fill={C.paper} opacity={fadeIn(f, c2, 6)}>Ideal-X</text>
        <text x={540} y={400} textAnchor="middle" fontFamily={FONT.display} fontWeight={700} fontSize={50} fill={C.amberSoft} direction="rtl"
          opacity={fadeIn(f, c3 + 22, 8)}>أرخص بنحو 37 مرة</text>
      </Svg>
      <div style={{position: 'absolute', left: 70, top: 1215, fontFamily: FONT.latin, fontSize: 26, color: 'rgba(241,233,216,0.7)'}}>
        Source: M. Levinson, The Box (2006)
      </div>
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------ s08 the patents
export const DocumentGlobal: React.FC<SceneProps> = (p) => {
  const f = useCurrentFrame();
  const c1 = at(p, 1), c2 = at(p, 2);
  const stampAt = Math.max(c1 + 8, endOf(p, 1) - 14);
  const fly = tw(f, [c2, c2 + 20], [0, 1], easeOut);
  const seal = keys(f, [[c2 + 10, 0], [c2 + 22, 1]]);
  const sealY = 700;
  return (
    <AbsoluteFill>
      <NoirBg />
      <Svg>
        <circle cx={540} cy={780} r={430} fill="rgba(224,164,58,0.08)" opacity={1 - fly} />
        <g transform={`translate(540,${780 - fly * 160}) scale(${1 - fly * 0.85})`} opacity={1 - tw(f, [c2 + 14, c2 + 20], [0, 1])}>
          <g transform="translate(-40,20)"><Paper w={420} h={540} title="PATENT" lines={8} rot={-7} /></g>
          <g transform="translate(30,0)"><Paper w={420} h={540} title="PATENT" lines={8} rot={4} /></g>
          {f >= stampAt && <g transform={`translate(20,40) scale(${keys(f, [[stampAt, 1.8], [stampAt + 5, 1]])})`}><Stamp text="ROYALTY-FREE" sub="بلا رسوم" /></g>}
        </g>
        {seal > 0 && <g transform={`translate(540,${sealY}) scale(${seal})`}><Seal text="ISO" r={150} /></g>}
        {f < c2 && (
          <Figure f={f} x={170} y={1250} scale={1.0} seed="mc60" outfit={CAST.mclean1960s}
            pose={posesAt(f, [[0, POSES.stand], [c1, POSES.present]])} expr={f < c1 ? 'neutral' : 'smile'} />
        )}
      </Svg>
      <Label text="ما لا يعرفه كثيرون" x={540} y={150} f={f} at={4} size={48} />
      {f >= c2 + 14 && <Label text="المنظمة الدولية للمعايير" x={540} y={900} f={f} at={c2 + 18} size={46} />}
      {f >= c2 + 14 && <Label text="ISO — International Organization for Standardization" latin x={540} y={1010} f={f} at={c2 + 24} size={24} />}
    </AbsoluteFill>
  );
};
