// Founder's pick of the two looks (2026-12-25): the Three.js wood with Blender's flame, motion and shadows. Approved look for NFQ 3D shots.
// Light: three-d/bake.py + scenes/candle_mix2.py. Motion below is candle_desk.py line for line, so timing and sway are Blender's.
import React, {useEffect, useLayoutEffect, useMemo, useState} from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame, useDelayRender, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {C} from '../theme';
import {CandleEvents, CandleProps, moveCamera} from './CandleThree';
import {Line} from './Wide';

const DIR = 'projects/candle-mix2/plates/', SHIFT = 0.004, LUT = 48;
type Geo = {bg: number[]; ob: number[]; size: [number, number]; fov: number; matrix: number[]};
type Bake = {geo: Geo; tex: Record<string, THREE.Texture>; grade: THREE.Data3DTexture};

const half = async (n: string) => {
  const r = await fetch(staticFile(`${DIR}${n}.bin`));
  if (!r.ok) throw new Error(`${n}.bin missing: run tools/shot.py candle-mix2`);
  return new Uint16Array(await r.arrayBuffer());
};
const load = async (): Promise<Bake> => {
  const geo = (await (await fetch(staticFile(`${DIR}geo.json`))).json()) as Geo, tex: Bake['tex'] = {};
  await Promise.all(['bg', 'ob'].flatMap((l) => ['left', 'right', 'moon'].map((g) => `${l}_${g}`)).map(async (n) => {
    const t = new THREE.DataTexture(await half(n), geo.size[0], geo.size[1], THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true;
    tex[n] = t;
  }));
  const grade = new THREE.Data3DTexture(await half('grade'), LUT, LUT, LUT);
  grade.format = THREE.RGBAFormat; grade.type = THREE.HalfFloatType;
  grade.minFilter = grade.magFilter = THREE.LinearFilter; grade.needsUpdate = true;
  return {geo, tex, grade};
};

// candle_desk.py: core.track + _flicker + sway
const ease = (t: number) => { const x = Math.min(1, Math.max(0, t)); return x * x * x * (x * (x * 6 - 15) + 10); };
const track = (keys: number[][], f: number) => {
  if (f <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) if (f <= keys[i][0]) return keys[i - 1][1] + (keys[i][1] - keys[i - 1][1]) * ease((f - keys[i - 1][0]) / (keys[i][0] - keys[i - 1][0]));
  return keys[keys.length - 1][1];
};
const flicker = (f: number, e: CandleEvents) => track([[e.ignite, 0], [e.ignite + 5, 0.55], [e.ignite + 11, 0.3], [e.settled, 1]], f)
  * (1 + 0.045 * Math.sin(f * 0.83) + 0.03 * Math.sin(f * 2.17 + 1.3) + 0.02 * Math.sin(f * 3.71));
const sway = (f: number) => 0.0012 * Math.sin(f * 0.31) + 0.0007 * Math.sin(f * 0.97);
const BAKED = flicker(0, {ignite: -90, settled: -60}); // the light level the stills were made at

const GRADE = `precision highp sampler3D; uniform sampler3D tG;
  vec3 grade(vec3 c){ vec3 p = clamp((log2(max(c, vec3(1e-6))) + 14.0) / 20.0, 0.0, 1.0); return texture(tG, (p * ${LUT - 1}.0 + 0.5) / ${LUT}.0).rgb; }`;

const Room: React.FC<{bake: Bake; events: CandleEvents}> = ({bake, events}) => {
  const f = useCurrentFrame(), {durationInFrames: n} = useVideoConfig();
  const {camera} = useThree();
  const w = useMemo(() => {
    const root = new THREE.Group(), {geo, tex, grade} = bake, tG = {value: grade};
    const proj = new THREE.PerspectiveCamera(geo.fov, 16 / 9, 0.01, 50), world = new THREE.Matrix4().fromArray(geo.matrix);
    proj.updateProjectionMatrix();
    const uP = {value: new THREE.Matrix4().multiplyMatrices(proj.projectionMatrix, world.invert())}, uK = {value: 0}, uMix = {value: 0.5};
    for (const l of ['bg', 'ob'] as const) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(geo[l]), 3));
      root.add(new THREE.Mesh(g, new THREE.ShaderMaterial({side: THREE.DoubleSide,
        uniforms: {uP, uK, uMix, tG, tL: {value: tex[`${l}_left`]}, tR: {value: tex[`${l}_right`]}, tM: {value: tex[`${l}_moon`]}},
        vertexShader: `uniform mat4 uP; varying vec4 vP; void main(){ vP = uP * modelMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: `${GRADE} uniform sampler2D tL, tR, tM; uniform float uK, uMix; varying vec4 vP;
          void main(){ vec2 uv = vP.xy / vP.w * 0.5 + 0.5;
            gl_FragColor = vec4(grade(mix(texture2D(tL, uv).rgb, texture2D(tR, uv).rgb, uMix) * uK + texture2D(tM, uv).rgb), 1.0); }`})));
    }
    // Blender's flame: the same turned profile and emission
    const g = new THREE.LatheGeometry(new THREE.SplineCurve([[0, 0], [0.0034, 0.004], [0.005, 0.01], [0.0046, 0.017], [0.0028, 0.026], [0.0011, 0.034], [0, 0.039]]
      .map(([r, z]) => new THREE.Vector2(r, z))).getPoints(48).map((p) => new THREE.Vector2(Math.max(0, p.x), p.y)), 64);
    g.rotateX(Math.PI / 2);
    const uE = {value: 0};
    const flame = new THREE.Mesh(g, new THREE.ShaderMaterial({side: THREE.FrontSide, transparent: true, depthWrite: false, uniforms: {tG, uE},
      vertexShader: `varying vec3 vN, vV; void main(){ vec4 q = modelViewMatrix * vec4(position, 1.0); vN = normalMatrix * normal; vV = q.xyz; gl_Position = projectionMatrix * q; }`,
      fragmentShader: `${GRADE} uniform float uE; varying vec3 vN, vV; void main(){ // soft rim, as the camera saw it in Blender
        float a = smoothstep(0.0, 0.55, abs(dot(normalize(vN), normalize(vV)))); gl_FragColor = vec4(grade(vec3(1.0, 0.50, 0.14) * uE), a); }`}));
    flame.position.set(0.06, 0.2, 0.158); root.add(flame);
    return {root, uK, uMix, uE, flame};
  }, [bake]);
  useLayoutEffect(() => {
    const k = flicker(f, events), s = Math.max(0.001, Math.min(1, k)), d = sway(f), r = k > 0.01 ? 0.8 + 0.2 * s : 0.001;
    w.uK.value = k / BAKED;
    w.uMix.value = (d * 2 + SHIFT) / (2 * SHIFT); // the lamp's place between the two baked ends
    w.uE.value = 14 * k;
    w.flame.visible = k > 0.01; w.flame.scale.set(r, r, s); w.flame.rotation.set(0, d * 28, 0);
    moveCamera(camera, f, n);
  }, [f, n, events, w, camera]);
  return <primitive object={w.root} />;
};

export const CandleMix2: React.FC<CandleProps> = ({texts, events}) => {
  const {width, height} = useVideoConfig();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [bake, setBake] = useState<Bake | null>(null);
  const [handle] = useState(() => delayRender('Blender light'));
  useEffect(() => { load().then(setBake).catch(cancelRender); }, [cancelRender]);
  useEffect(() => { if (bake) continueRender(handle); }, [bake, handle, continueRender]);
  return (
    <AbsoluteFill style={{background: C.black}}>
      {bake ? (
        <ThreeCanvas width={width} height={height} camera={{fov: 35.05, near: 0.02, far: 20}} gl={{antialias: true}}>
          <color attach="background" args={['#000000']} />
          <Room bake={bake} events={events} />
        </ThreeCanvas>
      ) : null}
      {texts.map((t) => <Line key={t.text} t={t} />)}
    </AbsoluteFill>
  );
};
