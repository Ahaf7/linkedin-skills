// Maps from Natural Earth (public domain) via world-atlas (ISC) and US Census boundaries via us-atlas (ISC).
import React, {useMemo} from 'react';
import {geoGraticule10, geoMercator, geoOrthographic, geoPath, GeoProjection} from 'd3-geo';
import {feature, mesh} from 'topojson-client';
import world50 from 'world-atlas/countries-50m.json';
import world110 from 'world-atlas/land-110m.json';
import usStates from 'us-atlas/states-10m.json';
import {C, FONT} from '../theme';

type LonLat = [number, number];
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const topo = (t: unknown) => t as any;

/** Regional map with a projection fitted to a lon/lat box inside a pixel box. */
export const useRegion = (box: [LonLat, LonLat], px: [[number, number], [number, number]]) =>
  useMemo(() => {
    const [[x0, y0], [x1, y1]] = box;
    // MultiPoint of the corners (a Polygon would depend on ring winding and can select the whole globe)
    const frame = {type: 'MultiPoint', coordinates: [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]};
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    // clipExtent keeps only the visible coastline in the SVG path (the full 50m world is slow to paint every frame)
    return geoMercator().fitExtent(px, frame as any).clipExtent([[-60, -60], [1140, 1980]]);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [JSON.stringify([box, px])]);

export const RegionMap: React.FC<{proj: GeoProjection; land?: string; water?: string; states?: boolean}> = ({
  proj, land = '#E9DFC8', water = '#9DBCC4', states = true,
}) => {
  const paths = useMemo(() => {
    const p = geoPath(proj);
    const countries = feature(topo(world50), topo(world50).objects.countries);
    const borders = mesh(topo(usStates), topo(usStates).objects.states, (a: unknown, b: unknown) => a !== b);
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return {land: p(countries as any) ?? '', states: p(borders as any) ?? ''};
  }, [proj]);
  return (
    <g>
      <rect x={-2000} y={-2000} width={6000} height={6000} fill={water} />
      <path d={paths.land} fill={land} stroke={C.ink} strokeWidth={3} strokeLinejoin="round" />
      {states && <path d={paths.states} fill="none" stroke="rgba(27,26,23,0.25)" strokeWidth={2} />}
    </g>
  );
};

export const lineD = (proj: GeoProjection, pts: LonLat[]) =>
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  geoPath(proj)({type: 'LineString', coordinates: pts} as any) ?? '';

/** Sea route of the Ideal-X, Newark to Houston (around Florida). Approximate track for illustration. */
export const ROUTE_NEWARK_HOUSTON: LonLat[] = [
  [-74.13, 40.69], [-74.0, 40.52], [-73.7, 40.1], [-74.4, 38.7], [-75.0, 35.6], [-77.3, 33.1], [-79.6, 30.6],
  [-79.85, 27.2], [-79.95, 25.4], [-81.3, 24.35], [-83.6, 24.6], [-87.5, 27.3], [-92.5, 28.7], [-94.6, 29.25],
  [-94.95, 29.55], [-95.27, 29.73],
];

export const Pin: React.FC<{x: number; y: number; label: string; side?: 1 | -1; o?: number}> = ({x, y, label, side = 1, o = 1}) => (
  <g opacity={o}>
    <circle cx={x} cy={y} r={14} fill={C.amber} stroke={C.ink} strokeWidth={5} />
    <text x={x + side * 28} y={y + 2} fill={C.ink} fontFamily={FONT.display} fontWeight={700} fontSize={50}
      textAnchor={side === 1 ? 'end' : 'start'} /* rtl text: 'end' extends to the right */ dominantBaseline="central" direction="rtl"
      stroke={C.paper} strokeWidth={10} paintOrder="stroke">{label}</text>
  </g>
);

// ---------------------------------------------------------------- globe
export const LANES: {name: string; pts: LonLat[]}[] = [
  {name: 'asia-europe', pts: [[121.5, 31.2], [122.5, 25], [114, 12], [103.8, 1.3], [95, 6], [80, 6], [60, 12], [43.4, 12.6], [39.1, 21.5], [34, 27.5], [32.55, 29.9], [32.3, 31.3], [20, 34.5], [10, 37.5], [-5.6, 36], [-10, 40], [-6, 48.5], [4.1, 51.95]]},
  {name: 'gulf', pts: [[103.8, 1.3], [95, 6], [75, 10], [62, 21], [56.4, 26.4], [55.03, 25.0]]},
  {name: 'transatlantic', pts: [[4.1, 51.95], [-5, 50], [-40, 45], [-74.1, 40.65]]},
  {name: 'transpacific', pts: [[121.5, 31.2], [140, 35], [180, 42], [-150, 42], [-118.25, 33.73]]},
];
export const PORTS: {name: string; at: LonLat; dy?: number}[] = [
  {name: 'شنغهاي', at: [121.5, 31.2]}, {name: 'سنغافورة', at: [103.8, 1.3]}, {name: 'جبل علي', at: [55.03, 25.0]},
  {name: 'جدة', at: [39.1, 21.5], dy: 66}, {name: 'روتردام', at: [4.1, 51.95]}, {name: 'نيوآرك', at: [-74.1, 40.65]},
  {name: 'لوس أنجلوس', at: [-118.25, 33.73]},
];

export const Globe: React.FC<{cx: number; cy: number; r: number; rot: LonLat; lanes?: number; ports?: number; labels?: boolean}> = ({
  cx, cy, r, rot, lanes = 1, ports = 1, labels = true,
}) => {
  const proj = useMemo(() => geoOrthographic().scale(r).translate([cx, cy]).rotate([-rot[0], -rot[1]]).clipAngle(90), [cx, cy, r, rot]);
  const p = geoPath(proj);
  const land = useMemo(() => feature(topo(world110), topo(world110).objects.land), []);
  return (
    <g>
      <circle cx={cx} cy={cy} r={r + 10} fill="rgba(224,164,58,0.08)" />
      <circle cx={cx} cy={cy} r={r} fill="#16364A" stroke={C.amber} strokeWidth={4} />
      {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
      <path d={p(geoGraticule10() as any) ?? ''} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={1.5} />
      {/* eslint-disable-next-line @typescript-eslint/no-explicit-any */}
      <path d={p(land as any) ?? ''} fill="#2F5A52" stroke="rgba(241,233,216,0.55)" strokeWidth={2} />
      {LANES.map((l) => (
        <path key={l.name} d={lineD(proj, l.pts)} fill="none" stroke={C.amber} strokeWidth={5} strokeLinecap="round"
          pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - lanes} />
      ))}
      {PORTS.map((pt, i) => {
        const xy = proj(pt.at);
        // visible hemisphere only
        const [lx, ly] = [pt.at[0] + rot[0] * 0, pt.at[1]];
        const vis = xy && geoPath(proj)({type: 'Point', coordinates: [lx, ly]} as never);
        if (!xy || !vis) return null;
        const o = Math.max(0, Math.min(1, ports * PORTS.length - i));
        return (
          <g key={pt.name} opacity={o}>
            <circle cx={xy[0]} cy={xy[1]} r={11} fill={C.paper} stroke={C.ink} strokeWidth={4} />
            {labels && <text x={xy[0]} y={xy[1] - 26 + (pt.dy ?? 0)} textAnchor="middle" fontFamily={FONT.display} fontWeight={700} fontSize={34}
              fill={C.paper} stroke={C.noir} strokeWidth={8} paintOrder="stroke">{pt.name}</text>}
          </g>
        );
      })}
    </g>
  );
};
