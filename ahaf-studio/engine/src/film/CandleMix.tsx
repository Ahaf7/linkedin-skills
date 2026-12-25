// The mix: Blender computes the light, shadows and materials once (three-d/bake.py), Three.js projects them on the same
// geometry and does everything that moves: camera, flame, flicker, halo, dust. Comparison shot, not an approved style.
import React, {useEffect, useLayoutEffect, useMemo, useState} from 'react';
import {AbsoluteFill, staticFile, useCurrentFrame, useDelayRender, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {C} from '../theme';
import {CandleEvents, CandleProps, burn, liveFlame, moveCamera} from './CandleThree';
import {Line} from './Wide';

const DIR = 'projects/candle-mix/plates/';
type Geo = {bg: number[]; ob: number[]; size: [number, number]; fov: number; matrix: number[]};
type Bake = {geo: Geo; tex: Record<string, THREE.Texture>};

const load = async (): Promise<Bake> => {
  const geo = (await (await fetch(staticFile(`${DIR}geo.json`))).json()) as Geo;
  const tex: Bake['tex'] = {};
  await Promise.all(['bg_candle', 'bg_moon', 'ob_candle', 'ob_moon'].map(async (n) => {
    const d = new Uint16Array(await (await fetch(staticFile(`${DIR}${n}.bin`))).arrayBuffer());
    const t = new THREE.DataTexture(d, geo.size[0], geo.size[1], THREE.RGBAFormat, THREE.HalfFloatType);
    t.minFilter = t.magFilter = THREE.LinearFilter; t.generateMipmaps = false; t.needsUpdate = true;
    tex[n] = t;
  }));
  return {geo, tex};
};

const Room: React.FC<{bake: Bake; events: CandleEvents}> = ({bake, events}) => {
  const f = useCurrentFrame(), {durationInFrames: n} = useVideoConfig();
  const {camera} = useThree();
  const w = useMemo(() => {
    const root = new THREE.Group(), {geo, tex} = bake;
    const proj = new THREE.PerspectiveCamera(geo.fov, 16 / 9, 0.01, 50), world = new THREE.Matrix4().fromArray(geo.matrix);
    proj.updateProjectionMatrix();
    const uP = {value: new THREE.Matrix4().multiplyMatrices(proj.projectionMatrix, world.invert())};
    const uCandle = {value: 0}, uMoon = {value: 1};
    for (const l of ['bg', 'ob'] as const) {
      const g = new THREE.BufferGeometry();
      g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(geo[l]), 3));
      const m = new THREE.ShaderMaterial({side: THREE.DoubleSide, uniforms: {uP, uCandle, uMoon, tC: {value: tex[`${l}_candle`]}, tM: {value: tex[`${l}_moon`]}},
        vertexShader: `uniform mat4 uP; varying vec4 vP; void main(){ vP = uP * modelMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
        fragmentShader: `uniform sampler2D tC, tM; uniform float uCandle, uMoon; varying vec4 vP;
          void main(){ vec2 uv = vP.xy / vP.w * 0.5 + 0.5; // linear light: the two groups simply add up
            vec3 c = texture2D(tC, uv).rgb * uCandle + texture2D(tM, uv).rgb * uMoon;
            float y = dot(c, vec3(0.2126, 0.7152, 0.0722)); // deeper shadows, same hue
            gl_FragColor = vec4(c * pow(max(y, 1e-5) / 0.18, 0.16), 1.0);
            #include <tonemapping_fragment>
            #include <colorspace_fragment>
          }`});
      root.add(new THREE.Mesh(g, m));
    }
    // the wick stands inside the flame, so the baked light burns it white: a dark live one covers it
    const wick = new THREE.Mesh(new THREE.CylinderGeometry(0.0011, 0.0013, 0.0135, 12), new THREE.MeshBasicMaterial({color: 0x120a06}));
    wick.rotation.x = Math.PI / 2; wick.position.set(0.06, 0.2, 0.1562); root.add(wick);
    return {root, live: liveFlame(root), uCandle};
  }, [bake]);
  useLayoutEffect(() => {
    w.uCandle.value = burn(f - 1, events).k + 0.012 * burn(f, events).spark;
    moveCamera(camera, f, n);
    w.live.update(f, events, camera);
  }, [f, n, events, w, camera]);
  return <primitive object={w.root} />;
};

export const CandleMix: React.FC<CandleProps> = ({texts, events}) => {
  const {width, height} = useVideoConfig();
  const {delayRender, continueRender, cancelRender} = useDelayRender();
  const [bake, setBake] = useState<Bake | null>(null);
  const [handle] = useState(() => delayRender('Blender light'));
  useEffect(() => { load().then(setBake).catch(cancelRender); }, [cancelRender]);
  useEffect(() => { if (bake) continueRender(handle); }, [bake, handle, continueRender]);
  return (
    <AbsoluteFill style={{background: C.black}}>
      {bake ? (
        <ThreeCanvas width={width} height={height} camera={{fov: 35.05, near: 0.02, far: 20}}
          gl={{antialias: true, toneMapping: THREE.AgXToneMapping, toneMappingExposure: 1}}>
          <color attach="background" args={['#000000']} />
          <Room bake={bake} events={events} />
        </ThreeCanvas>
      ) : null}
      {texts.map((t) => <Line key={t.text} t={t} />)}
    </AbsoluteFill>
  );
};
