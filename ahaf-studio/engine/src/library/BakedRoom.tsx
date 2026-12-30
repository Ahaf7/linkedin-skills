// A Blender room shown live: light computed once per camera (three-d/petrov_room.py) in two groups, `cold` and `alarm`,
// added here in linear light and graded with Blender's own view transform. The approved mix for NFQ 3D shots.
//   mode '3d'   the light is projected on the exact geometry: the camera really travels through the room;
//   mode '25d'  the same two layers (room / foreground) as flat pictures that move at different speeds: far cheaper.
import React, {useEffect, useLayoutEffect, useMemo, useState} from 'react';
import {AbsoluteFill, staticFile, useDelayRender, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {geoMercator, geoPath} from 'd3-geo';
import {feature, merge} from 'topojson-client';
import world from 'world-atlas/countries-50m.json';
import {FONT, loadFonts} from '../theme';

const LUT = 48;
type Cam = {size: [number, number]; fov: number; matrix: number[]; pos: number[]; at: number[]; lens: number; wall: number[][]};
type Data = {cam: Cam; tex: Record<string, THREE.Texture>; grade: THREE.Data3DTexture; geo?: Record<string, Float32Array>; word: THREE.Texture};

const buf = async (p: string) => {
  const r = await fetch(staticFile(p));
  if (!r.ok) throw new Error(`${p} missing: run three-d/petrov_room.py`);
  return r.arrayBuffer();
};
/** Word ":maps": the hall at rest, two dim green electronic maps side by side (S6: the USSR and the USA). */
const drawMaps = (g: CanvasRenderingContext2D) => {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const topo = world as any, all = topo.objects.countries.geometries;
  const half = (ids: string[], x0: number, rotate: number, clip: [[number, number], [number, number]]) => {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    const shape = merge(topo, all.filter((q: any) => ids.includes(String(q.id)))) as any;
    const box = {type: 'MultiPoint' as const, coordinates: [clip[0], clip[1]]};
    const pr = geoMercator().rotate([rotate, 0]).fitExtent([[x0 + 40, 130], [x0 + 650, 700]], box).clipExtent([[x0 + 20, 100], [x0 + 670, 730]]), path = geoPath(pr, g);
    g.beginPath(); path(feature(topo, topo.objects.countries) as never); g.strokeStyle = 'rgba(110,190,150,0.20)'; g.lineWidth = 2; g.stroke();
    g.beginPath(); path(shape); g.fillStyle = 'rgba(96,190,140,0.30)'; g.fill(); g.strokeStyle = 'rgba(150,235,190,0.95)'; g.lineWidth = 4; g.stroke();
    g.strokeStyle = 'rgba(110,190,150,0.55)'; g.lineWidth = 4; g.strokeRect(x0 + 20, 100, 650, 630);
  };
  half(['643', '804', '112', '398', '860', '795', '417', '762', '268', '051', '031', '498', '440', '428', '233'], 20, -100, [[24, 36], [179, 74]]);
  half(['840'], 730, 97, [[-126, 23], [-66, 51]]);
};
/** The word on the wall screen, drawn once as a transparent texture (Arabic shaping comes from the browser). */
const wordTexture = async (word: string) => {
  await loadFonts();
  await document.fonts.load(`700 300px "${FONT.kufi}"`, word || 'ا');
  const c = document.createElement('canvas');
  c.width = 1440; c.height = 832;
  const g = c.getContext('2d') as CanvasRenderingContext2D;
  g.direction = 'rtl'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillStyle = '#fff';
  g.font = `700 430px "${FONT.kufi}"`;
  if (word === ':maps') drawMaps(g);
  else g.fillText(word, 720, 400);
  const t = new THREE.CanvasTexture(c);
  t.minFilter = THREE.LinearFilter; t.generateMipmaps = false;
  return t;
};
const load = async (dir: string, name: string, deep: boolean, word: string): Promise<Data> => {
  const cam = JSON.parse(new TextDecoder().decode(await buf(`${dir}/${name}/cam.json`))) as Cam;
  const tex: Data['tex'] = {};
  await Promise.all(['bg_cold', 'bg_alarm', 'fg_cold', 'fg_alarm'].map(async (n) => {
    const t = new THREE.DataTexture(new Uint16Array(await buf(`${dir}/${name}/${n}.bin`)), cam.size[0], cam.size[1], THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
    tex[n] = t;
  }));
  const grade = new THREE.Data3DTexture(new Uint16Array(await buf(`${dir}/grade.bin`)), LUT, LUT, LUT);
  grade.format = THREE.RGBAFormat; grade.type = THREE.HalfFloatType;
  grade.minFilter = grade.magFilter = THREE.LinearFilter; grade.needsUpdate = true;
  const geo = deep ? {bg: new Float32Array(await buf(`${dir}/${name}/bg.geo`)), fg: new Float32Array(await buf(`${dir}/${name}/fg.geo`))} : undefined;
  return {cam, tex, grade, geo, word: await wordTexture(word)};
};
const cache = new Map<string, Promise<Data>>();

export type Move = {
  zoom?: number;   // 25d: room scale (>= 1); 3d: metres travelled toward the target
  x?: number; y?: number; // 25d: room shift in screen halves; 3d: metres sideways / up
  par?: number;    // 25d: how much faster the foreground moves than the room (0.5 = half again)
};
const GRADE = `precision highp sampler3D; uniform sampler3D tG;
  vec3 grade(vec3 c){ vec3 p = clamp((log2(max(c, vec3(1e-6))) + 14.0) / 20.0, 0.0, 1.0); return texture(tG, (p * ${LUT - 1}.0 + 0.5) / ${LUT}.0).rgb; }`;

const World: React.FC<{d: Data; deep: boolean; move: Move; cold: number; alarm: number; word: number; maps: boolean}> = ({d, deep, move, cold, alarm, word, maps}) => {
  const {camera} = useThree();
  const w = useMemo(() => {
    const root = new THREE.Group(), {cam, tex} = d, u = {tG: {value: d.grade}, uC: {value: 0}, uA: {value: 0}, uW: {value: 0}};
    const proj = new THREE.PerspectiveCamera(cam.fov, cam.size[0] / cam.size[1], 0.01, 50), world = new THREE.Matrix4().fromArray(cam.matrix);
    proj.updateProjectionMatrix();
    const uP = {value: new THREE.Matrix4().multiplyMatrices(proj.projectionMatrix, world.clone().invert())};
    const layer = {bg: {value: new THREE.Vector4(1, 1, 0, 0)}, fg: {value: new THREE.Vector4(1, 1, 0, 0)}}; // scale, scale, x, y
    const frag = `${GRADE} uniform sampler2D tC, tA; uniform float uC, uA; varying vec4 vP;`;
    (['bg', 'fg'] as const).forEach((l, i) => {
      const uniforms = {...u, uP, uL: layer[l], tC: {value: tex[`${l}_cold`]}, tA: {value: tex[`${l}_alarm`]}};
      let g: THREE.BufferGeometry;
      if (deep && d.geo) {
        g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.BufferAttribute(d.geo[l], 3));
      } else g = new THREE.PlaneGeometry(2, 2);
      const m = new THREE.Mesh(g, new THREE.ShaderMaterial({side: THREE.DoubleSide, uniforms, transparent: !deep, depthTest: deep, depthWrite: deep,
        vertexShader: deep
          ? `uniform mat4 uP; varying vec4 vP; void main(){ vP = uP * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`
          : `uniform vec4 uL; varying vec4 vP; void main(){ vP = vec4(position.xy, 0.0, 1.0); gl_Position = vec4(position.xy * uL.xy + uL.zw, 0.0, 1.0); }`,
        fragmentShader: `${frag} void main(){ vec2 uv = vP.xy / vP.w * 0.5 + 0.5; vec4 a = texture2D(tC, uv), b = texture2D(tA, uv);
          gl_FragColor = vec4(grade(a.rgb * uC + b.rgb * uA), ${deep || l === 'bg' ? '1.0' : 'a.a'}); }`}));
      m.frustumCulled = false; m.renderOrder = i * 2;
      root.add(m);
    });
    // the word sits on the wall screen, in the room's perspective
    const q = new THREE.BufferGeometry(), [a, b, c, e] = cam.wall;
    q.setAttribute('position', new THREE.BufferAttribute(new Float32Array([...a, ...b, ...c, ...a, ...c, ...e]), 3));
    q.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0]), 2));
    const t = new THREE.Mesh(q, new THREE.ShaderMaterial({side: THREE.DoubleSide, transparent: true, depthWrite: false, depthTest: deep,
      uniforms: {...u, uP, uL: layer.bg, tW: {value: d.word}, uM: {value: maps ? 1 : 0}},
      vertexShader: deep
        ? `varying vec2 vU; void main(){ vU = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`
        : `uniform mat4 uP; uniform vec4 uL; varying vec2 vU; void main(){ vU = uv; vec4 p = uP * vec4(position, 1.0); gl_Position = vec4(p.xy * uL.xy + uL.zw * p.w, 0.0, p.w); }`,
      fragmentShader: `${GRADE} uniform sampler2D tW; uniform float uW, uM; varying vec2 vU; void main(){ vec4 w = texture2D(tW, vU);
        gl_FragColor = vec4(uM > 0.5 ? grade(vec3(0.20, 0.42, 0.30) * uW) : grade(vec3(1.0, 0.84, 0.70) * 1.5 * uW), w.a * min(1.0, uW)); }`}));
    t.frustumCulled = false; t.renderOrder = 1;
    root.add(t);
    return {root, u, layer};
  }, [d, deep, maps]);
  useLayoutEffect(() => {
    w.u.uC.value = cold; w.u.uA.value = alarm; w.u.uW.value = word;
    const {zoom = deep ? 0 : 1.04, x = 0, y = 0, par = 0.5} = move, c = camera as THREE.PerspectiveCamera;
    if (deep) {
      const pos = new THREE.Vector3(...(d.cam.pos as [number, number, number])), at = new THREE.Vector3(...(d.cam.at as [number, number, number]));
      const dir = at.clone().sub(pos).normalize(), right = dir.clone().cross(new THREE.Vector3(0, 0, 1)).normalize();
      c.up.set(0, 0, 1);
      c.position.copy(pos).addScaledVector(dir, zoom).addScaledVector(right, x).add(new THREE.Vector3(0, 0, y));
      c.lookAt(at);
      c.fov = (2 * Math.atan(18 / d.cam.lens) * 180) / Math.PI; c.near = 0.02; c.far = 30;
      c.updateProjectionMatrix(); c.updateMatrixWorld();
    } else {
      const z = 1 + (zoom - 1) * (1 + par);
      w.layer.bg.value.set(zoom, zoom, x, y);
      w.layer.fg.value.set(z, z, x * (1 + par), y * (1 + par));
    }
  });
  return <primitive object={w.root} />;
};

export const BakedRoom: React.FC<{dir?: string; shot: string; mode?: '3d' | '25d'; move?: Move; cold?: number; alarm?: number; word?: string; wordOn?: number}> = ({
  dir = 'projects/petrov/room', shot, mode = '25d', move = {}, cold = 1, alarm = 0, word = 'إطلاق', wordOn,
}) => {
  const {width, height} = useVideoConfig();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const deep = mode === '3d';
  const [d, setD] = useState<Data | null>(null);
  const [handle] = useState(() => delayRender(`room ${shot}`));
  useEffect(() => {
    const k = `${dir}/${shot}/${mode}/${word}`;
    if (!cache.has(k)) cache.set(k, load(dir, shot, deep, word));
    (cache.get(k) as Promise<Data>).then(setD).catch(cancelRender);
  }, [dir, shot, mode, deep, word, cancelRender]);
  useEffect(() => { if (d) continueRender(handle); }, [d, handle, continueRender]);
  return (
    <AbsoluteFill style={{background: '#050608'}}>
      {d ? (
        <ThreeCanvas width={width} height={height} linear flat gl={{antialias: true}}>
          <color attach="background" args={['#050608']} />
          <World d={d} deep={deep} move={move} cold={cold} alarm={alarm} word={wordOn ?? (alarm > 0.3 ? 1 : 0)} maps={word === ':maps'} />
        </ThreeCanvas>
      ) : null}
    </AbsoluteFill>
  );
};
