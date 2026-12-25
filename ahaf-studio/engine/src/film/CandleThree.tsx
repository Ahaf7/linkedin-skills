// The link-test candle desk again, drawn live by Three.js inside Remotion (no Blender plate), for a side by side comparison.
// Same sizes, camera path and named events as three-d/scenes/candle_desk.py. Units: metres, Z up.
// Everything is a pure function of the frame: no clock, no useFrame, no unseeded random.
import React, {useLayoutEffect, useMemo} from 'react';
import {AbsoluteFill, Easing, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {ThreeCanvas} from '@remotion/three';
import {useThree} from '@react-three/fiber';
import * as THREE from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {C} from '../theme';
import {Line, WideText} from './Wide';

export type CandleEvents = {ignite: number; settled: number};
export type CandleProps = {fps: number; frames: number; texts: WideText[]; events: CandleEvents};

/** Everything worth tuning is here: look, light and motion. */
export const T = {
  candela: 0.3, flameColor: [1.0, 0.6, 0.27], exposure: 1.0, contrast: 1.0,
  bounce: 0.025, env: 0.32, moon: 0.3, glow: 0.3, dust: 14,
  camFrom: [0.1, -1.16, 0.4], camTo: [0.04, -0.94, 0.33], camTarget: [0.1, 0.1, 0.115],
};
export const CANDLE = new THREE.Vector3(0.06, 0.2, 0);

// ---- seeded noise and textures
const hash = (x: number, y: number, s: number) => {
  let h = Math.imul(x, 374761393) ^ Math.imul(y, 668265263) ^ Math.imul(s, 1274126177);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
};
const vnoise = (x: number, y: number, s: number) => {
  const i = Math.floor(x), j = Math.floor(y), a = x - i, b = y - j, u = a * a * (3 - 2 * a), v = b * b * (3 - 2 * b);
  const l = (p: number, q: number, t: number) => p + (q - p) * t;
  return l(l(hash(i, j, s), hash(i + 1, j, s), u), l(hash(i, j + 1, s), hash(i + 1, j + 1, s), u), v);
};
const fbm = (x: number, y: number, s: number, oct = 5) => {
  let v = 0, a = 0.5, n = 0;
  for (let k = 0; k < oct; k++) { v += a * vnoise(x, y, s + k); n += a; x *= 2.03; y *= 2.03; a *= 0.5; }
  return v / n;
};
const ss = (a: number, b: number, x: number) => { const t = Math.min(1, Math.max(0, (x - a) / (b - a))); return t * t * (3 - 2 * t); };

/** fn(u, v) -> 0..1; `tint` gives a colour map (linear in, sRGB stored), without it a grey data map (bump, roughness). */
export const tex = (w: number, h: number, fn: (u: number, v: number) => number, tint?: (n: number) => number[]) => {
  const d = new Uint8Array(w * h * 4), c = new THREE.Color();
  for (let y = 0, p = 0; y < h; y++) for (let x = 0; x < w; x++, p += 4) {
    const n = fn((x + 0.5) / w, (y + 0.5) / h);
    if (tint) { const [r, g, b] = tint(n); c.setRGB(r, g, b).convertLinearToSRGB(); d[p] = c.r * 255; d[p + 1] = c.g * 255; d[p + 2] = c.b * 255; }
    else d[p] = d[p + 1] = d[p + 2] = n * 255;
    d[p + 3] = 255;
  }
  const t = new THREE.DataTexture(d, w, h);
  t.colorSpace = tint ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true;
  return t;
};
const ramp = (c: number[], lo = 0.45) => (n: number) => { const k = lo + (1 - lo) * ss(0.3, 0.7, n); return c.map((x) => x * k); };

const FLAME_VERT = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
const FLAME_FRAG = `
varying vec2 vUv; uniform float uK, uBase, uTip, uSpark;
void main(){
  float y = vUv.y * 1.25 - 0.12;                       // 0 at the wick, 1 at the tip
  float h = max(uK, 0.02);
  float t = y / h;
  float x = (vUv.x - 0.5) * 2.0 - mix(uBase, uTip, clamp(t, 0.0, 1.0) * clamp(t, 0.0, 1.0));  // the tip follows late
  float w = 0.40 * pow(clamp(t + 0.10, 0.0, 1.0), 0.55) * pow(clamp(1.0 - t, 0.0, 1.0), 0.80) * 1.75 * mix(0.6, 1.0, h);
  float soft = mix(0.05, 0.13, clamp(t, 0.0, 1.0));
  float body = smoothstep(w + soft, w - soft, abs(x)) * step(-0.1, t) * smoothstep(1.04, 0.90, t) * smoothstep(0.0, 0.06, uK);
  float core = smoothstep(w, 0.0, abs(x));
  vec3 col = mix(vec3(1.0, 0.30, 0.04), vec3(1.0, 0.72, 0.30), core);
  col = mix(col, vec3(1.0, 0.36, 0.08), smoothstep(0.62, 1.0, t));
  float lum = mix(1.6, 9.0, core) * mix(0.25, 1.0, smoothstep(0.02, 0.42, t)) * mix(1.0, 0.55, smoothstep(0.7, 1.0, t));
  vec3 outc = col * lum * body;
  outc += vec3(0.06, 0.16, 0.75) * body * smoothstep(0.24, 0.0, t) * 0.9;                 // blue foot
  outc += vec3(1.0, 0.22, 0.03) * uSpark * 4.0 * smoothstep(0.13, 0.0, length(vec2(x, y * 1.6))); // ember before the flame
  gl_FragColor = vec4(outc, max(body * 0.92, 0.0));
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`;

/** Flame, halo and dust: drawn live, whatever lights the room. */
export const liveFlame = (root: THREE.Object3D) => {
  // flame and halo
  const fm = new THREE.ShaderMaterial({vertexShader: FLAME_VERT, fragmentShader: FLAME_FRAG, transparent: true, depthWrite: false,
    blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor,
    uniforms: {uK: {value: 0}, uBase: {value: 0}, uTip: {value: 0}, uSpark: {value: 0}}});
  const flame = new THREE.Mesh(new THREE.PlaneGeometry(0.026, 0.055), fm); flame.renderOrder = 3; root.add(flame);
  const hm = new THREE.ShaderMaterial({vertexShader: FLAME_VERT, transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending,
    uniforms: {uK: {value: 0}}, fragmentShader: `varying vec2 vUv; uniform float uK; void main(){ float r = length(vUv - 0.5) * 2.0;
      float g = 0.55 * exp(-r * 16.0) + 0.16 * exp(-r * 5.0) * smoothstep(1.0, 0.4, r);
      float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5;
      gl_FragColor = vec4(vec3(1.0, 0.46, 0.15) * g * uK + n / 255.0 * step(r, 1.0), 1.0); }`});
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(0.7, 0.7), hm); halo.renderOrder = 4; root.add(halo);
  // dust in the light: the quiet background layer
  const soft = tex(32, 32, (u, v) => ss(1, 0, 2 * Math.hypot(u - 0.5, v - 0.5)) ** 2);
  const dm = new THREE.PointsMaterial({size: 0.0034, map: soft, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true});
  const dg = new THREE.BufferGeometry();
  dg.setAttribute('position', new THREE.BufferAttribute(new Float32Array(T.dust * 3), 3));
  dg.setAttribute('color', new THREE.BufferAttribute(new Float32Array(T.dust * 3), 3));
  const dust = new THREE.Points(dg, dm); dust.frustumCulled = false; root.add(dust);
  const update = (f: number, events: CandleEvents, cam: THREE.Camera) => {
    const {k, spark} = burn(f, events), light = burn(f - 1, events).k; // the room answers one frame after the flame
    const sway = (g: number) => 0.0016 * flick(g, 400), s0 = sway(f), s1 = sway(f - 3);
    flame.position.set(CANDLE.x, CANDLE.y, 0.1615 + 0.0275 - 0.0053);
    flame.rotation.set(Math.PI / 2, 0, 0);
    fm.uniforms.uK.value = 0.86 * k; fm.uniforms.uSpark.value = spark;
    fm.uniforms.uBase.value = s0 * 12; fm.uniforms.uTip.value = s1 * 190; // tip lags the foot by three frames
    halo.position.set(CANDLE.x + s1, CANDLE.y, 0.18); halo.quaternion.copy(cam.quaternion); hm.uniforms.uK.value = T.glow * light;
    const p = dg.attributes.position as THREE.BufferAttribute, c = dg.attributes.color as THREE.BufferAttribute;
    for (let i = 0; i < T.dust; i++) {
      const r = (q: number) => hash(i, q, 500), g = f + 200 * r(4);
      p.setXYZ(i, -0.35 + 0.8 * r(1) + 0.03 * Math.sin(g * 0.021 + 6 * r(5)), -0.25 + 0.5 * r(2), 0.09 + 0.26 * r(3) + 0.00022 * f + 0.008 * Math.sin(g * 0.034));
      const d2 = (p.getX(i) - CANDLE.x) ** 2 + (p.getY(i) - CANDLE.y) ** 2 + (p.getZ(i) - 0.18) ** 2;
      const b = light * Math.min(0.5, 0.018 / (d2 + 0.02)) * (0.6 + 0.4 * Math.sin(g * 0.06));
      c.setXYZ(i, b, b * 0.55, b * 0.24);
    }
    p.needsUpdate = c.needsUpdate = true;
  };
  return {update};
};

/** Same camera path as the Blender scene. */
export const moveCamera = (cam: THREE.Camera, f: number, n: number) => {
  const u = interpolate(f, [0, n - 1], [0, 1]), e = u * u * u * (u * (u * 6 - 15) + 10);
  const from = new THREE.Vector3(...(T.camFrom as [number, number, number])), to = new THREE.Vector3(...(T.camTo as [number, number, number]));
  cam.up.set(0, 0, 1); cam.position.lerpVectors(from, to, e); cam.lookAt(...(T.camTarget as [number, number, number])); cam.updateMatrixWorld();
};

const build = () => {
  const root = new THREE.Group();
  const std = (o: THREE.MeshStandardMaterialParameters) => new THREE.MeshStandardMaterial(o);
  const add = (g: THREE.BufferGeometry, m: THREE.Material | THREE.Material[], p: number[], rz = 0, cast = true) => {
    const o = new THREE.Mesh(g, m); o.position.set(p[0], p[1], p[2]); o.rotation.z = rz;
    o.castShadow = cast; o.receiveShadow = true; root.add(o); return o;
  };
  // desk: long grain, fine pores, a slow change of tone
  const grain = (u: number, v: number) => {
    const X = u * 2.6, Y = v * 1.3, wob = 0.012 * fbm(X * 2.2, Y * 3, 5, 3);
    return 0.62 * fbm(X * 3.2, (Y + wob) * 95, 1, 3) + 0.38 * fbm(X * 5, (Y + wob) * 16, 9, 3);
  };
  const pores = (u: number, v: number) => 0.55 * grain(u, v) + 0.45 * vnoise(u * 90, v * 700, 21);
  const wood = std({map: tex(2048, 1024, grain, ramp([0.16, 0.075, 0.032])), bumpMap: tex(2048, 1024, pores), bumpScale: 1,
    roughnessMap: tex(1024, 512, (u, v) => 0.74 + 0.22 * (1 - grain(u, v))), roughness: 1});
  add(new THREE.BoxGeometry(2.6, 1.3, 0.05), wood, [0, 0.1, -0.025], 0, false);
  const wn = (u: number, v: number) => fbm(u * 30, v * 15, 40, 6);
  add(new THREE.PlaneGeometry(6, 3), std({map: tex(1024, 512, wn, ramp([0.075, 0.066, 0.056])), bumpMap: tex(1024, 512, wn), bumpScale: 6, roughness: 0.95}),
    [0, 1.3, 1], 0, false).rotation.set(Math.PI / 2, 0, 0);
  // book
  const rot = THREE.MathUtils.degToRad(-14), bx = new THREE.Vector3(-0.24, 0.1, 0);
  const at = (x: number, y: number, z: number) => { const q = new THREE.Vector3(x, y, z).applyAxisAngle(new THREE.Vector3(0, 0, 1), rot).add(bx); return [q.x, q.y, q.z]; };
  const hide = (u: number, v: number) => 0.6 * fbm(u * 130, v * 172, 60, 2) + 0.4 * fbm(u * 9, v * 12, 66, 3);
  const leather = std({map: tex(1024, 1024, hide, ramp([0.13, 0.032, 0.018], 0.55)), bumpMap: tex(1024, 1024, hide), bumpScale: 0.6, roughness: 0.5});
  const paper = [0.62, 0.5, 0.32];
  const leafU = (u: number, v: number) => 0.25 + 0.5 * vnoise(u * 60, v * 2, 71) + 0.25 * vnoise(u * 21, v * 5, 72);
  const leafV = (u: number, v: number) => leafU(v, u);
  const pu = std({map: tex(256, 256, leafU, ramp(paper, 0.5)), bumpMap: tex(256, 256, leafU), bumpScale: 1, roughness: 0.92});
  const pv = std({map: tex(256, 256, leafV, ramp(paper, 0.5)), bumpMap: tex(256, 256, leafV), bumpScale: 1, roughness: 0.92});
  add(new RoundedBoxGeometry(0.24, 0.32, 0.005, 3, 0.0018), leather, at(0, 0, 0.0026), rot);
  add(new THREE.BoxGeometry(0.222, 0.302, 0.045), [pu, pu, pv, pv, pv, pv], at(-0.004, 0, 0.0279), rot);
  add(new RoundedBoxGeometry(0.24, 0.32, 0.005, 3, 0.0018), leather, at(0, 0, 0.0532), rot);
  add(new RoundedBoxGeometry(0.006, 0.32, 0.0556, 3, 0.002), leather, at(-0.1235, 0, 0.0279), rot);
  // sheet: one corner lifts a little, as old paper does
  const sg = new THREE.PlaneGeometry(0.21, 0.29, 40, 52), sp = sg.attributes.position;
  for (let i = 0; i < sp.count; i++) {
    const c = Math.max(0, (sp.getX(i) / 0.105 - sp.getY(i) / 0.145) / 2 - 0.45);
    sp.setZ(i, 0.0011 + 0.022 * c * c + 0.0005 * vnoise(sp.getX(i) * 30 + 9, sp.getY(i) * 30 + 9, 81));
  }
  sg.computeVertexNormals();
  const stain = (u: number, v: number) => 0.7 * fbm(u * 3, v * 4, 90, 5) + 0.3 * fbm(u * 24, v * 32, 95, 3);
  add(sg, std({map: tex(512, 700, stain, ramp([0.66, 0.54, 0.36], 0.55)), bumpMap: tex(512, 700, stain), bumpScale: 0.5, roughness: 0.92, side: THREE.DoubleSide}),
    [0.3, -0.1, 0], THREE.MathUtils.degToRad(9));
  // holder, candle, wick
  const lathe = (pts: number[][], m: THREE.Material, cast = true) => {
    const g = new THREE.LatheGeometry(pts.map(([r, z]) => new THREE.Vector2(r, z)), 96); g.rotateX(Math.PI / 2);
    return add(g, m, [CANDLE.x, CANDLE.y, 0], 0, cast);
  };
  lathe([[0, 0.0005], [0.07, 0.0005], [0.0745, 0.0115], [0.0735, 0.0132], [0.071, 0.013], [0.064, 0.005], [0.024, 0.006], [0.018, 0.012],
    [0.0182, 0.0335], [0.0168, 0.035], [0.0145, 0.034], [0.0145, 0.0085], [0, 0.0085]],
    std({color: new THREE.Color(0.55, 0.33, 0.12), metalness: 1, roughness: 0.34, side: THREE.DoubleSide}));
  // wax: no subsurface scattering in real time, so the light inside the wax is an emissive gradient that follows the flame
  const wax = std({color: new THREE.Color(0.8, 0.66, 0.44), roughness: 0.45, emissive: new THREE.Color(1, 0.55, 0.25),
    emissiveMap: tex(4, 256, (_, v) => v), emissiveIntensity: 0});
  wax.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vZ;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvZ = position.z;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vZ;')
      .replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance *= 0.045 + 0.955 * exp(-(0.154 - vZ) * 60.0);');
  };
  lathe([[0, 0.009], [0.0135, 0.009], [0.0137, 0.06], [0.0135, 0.148], [0.0131, 0.1525], [0.012, 0.1535], [0.009, 0.151], [0, 0.149]], wax, false);
  lathe([[0.0011, 0.149], [0.001, 0.162], [0, 0.1625]], std({color: 0x050403, roughness: 1}), false);
  // contact shade under each object: the ambient part of the light has no shadow of its own
  const contact = (w: number, h: number, p: number[], rz: number, round: boolean, a: number) => {
    const m = new THREE.ShaderMaterial({transparent: true, depthWrite: false, uniforms: {uA: {value: a}, uE: {value: new THREE.Vector2(0.025 / w, 0.025 / h)}, uR: {value: round ? 1 : 0}},
      vertexShader: FLAME_VERT, fragmentShader: `varying vec2 vUv; uniform float uA, uR; uniform vec2 uE; void main(){ vec2 d = min(vUv, 1.0 - vUv) / uE;
        float b = smoothstep(0.0, 1.0, d.x) * smoothstep(0.0, 1.0, d.y); float c = smoothstep(1.0, 0.72, length(vUv - 0.5) * 2.0);
        gl_FragColor = vec4(0.0, 0.0, 0.0, uA * mix(b, c, uR)); }`});
    const o = add(new THREE.PlaneGeometry(w, h), m, [p[0], p[1], 0.0004], rz, false); o.receiveShadow = false;
  };
  contact(0.28, 0.36, [bx.x, bx.y], rot, false, 0.8);
  contact(0.225, 0.305, [0.3, -0.1], THREE.MathUtils.degToRad(9), false, 0.35);
  contact(0.19, 0.19, [CANDLE.x, CANDLE.y], 0, true, 0.8);
  // light: four shadowed points along the flame act as one small tall source, so edges soften with distance
  const col = new THREE.Color(...(T.flameColor as [number, number, number]));
  const pts = [[0.004, 0, -0.008], [-0.004, 0.003, 0], [0.003, -0.003, 0.009], [-0.002, 0, 0.018]].map((o) => {
    const l = new THREE.PointLight(col, 0, 0, 2); l.castShadow = true; l.shadow.mapSize.set(1024, 1024);
    l.shadow.camera.near = 0.01; l.shadow.camera.far = 4; l.shadow.bias = -0.0012; l.shadow.normalBias = 0.0015; l.shadow.radius = 3; root.add(l);
    return {l, o};
  });
  const hemi = new THREE.HemisphereLight(new THREE.Color(0.35, 0.16, 0.07), new THREE.Color(1, 0.42, 0.14), 0); hemi.position.set(0, 0, 1); root.add(hemi);
  const moon = new THREE.DirectionalLight(new THREE.Color(0.35, 0.48, 0.75), T.moon); moon.position.set(-1.5, -0.3, 1.3); root.add(moon);
  const live = liveFlame(root);
  return {root, pts, hemi, wax, live};
};

/** What the brass and the wood mirror: a dark room, a warm lit desk below, a small bright flame-side patch. */
const environment = (gl: THREE.WebGLRenderer) => {
  const s = new THREE.Scene(), m = (r: number, g: number, b: number) => new THREE.MeshBasicMaterial({color: new THREE.Color(r, g, b), side: THREE.DoubleSide});
  s.background = new THREE.Color(0.004, 0.003, 0.002);
  const d = new THREE.Mesh(new THREE.CircleGeometry(3, 40), m(0.12, 0.045, 0.014)); d.position.z = -1; s.add(d);
  const h = new THREE.Mesh(new THREE.CircleGeometry(1, 40), m(0.7, 0.28, 0.08)); h.position.z = -0.95; s.add(h);
  const w = new THREE.Mesh(new THREE.PlaneGeometry(0.5, 1.4), m(1.5, 0.7, 0.24)); w.position.set(1.4, -2, 1.4); w.lookAt(0, 0, 0); s.add(w);
  const p = new THREE.PMREMGenerator(gl), t = p.fromScene(s, 0.03).texture;
  p.dispose();
  return t;
};

export const flick = (f: number, s: number) => (vnoise(f * 0.21, 0.5, s) - 0.5) * 1.3 + (vnoise(f * 0.55, 0.5, s + 1) - 0.5) * 0.7;

/** motion-design: ember (anticipation) -> flare -> starved dip -> growth, small overshoot -> settle. Height and light are one event. */
export const burn = (f: number, ev: CandleEvents) => {
  const a = ev.ignite, z = ev.settled, clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
  const io = Easing.inOut(Easing.sin);
  const e = f <= a + 4 ? interpolate(f, [a, a + 4], [0, 0.62], {...clamp, easing: Easing.out(Easing.cubic)})
    : f <= a + 11 ? interpolate(f, [a + 4, a + 11], [0.62, 0.27], {...clamp, easing: io})
      : f <= z ? interpolate(f, [a + 11, z], [0.27, 1.05], {...clamp, easing: io}) : interpolate(f, [z, z + 14], [1.05, 1], {...clamp, easing: io});
  return {k: e * (1 + 0.075 * flick(f, 300)), spark: interpolate(f, [a - 6, a, a + 3, a + 6], [0, 1, 0.6, 0], clamp)};
};

const Desk: React.FC<{events: CandleEvents}> = ({events}) => {
  const f = useCurrentFrame(), {durationInFrames: n} = useVideoConfig();
  const {gl, scene, camera} = useThree();
  const w = useMemo(build, []);
  const env = useMemo(() => environment(gl), [gl]);
  useLayoutEffect(() => {
    const {k, spark} = burn(f, events), light = burn(f - 1, events).k; // the room answers one frame after the flame
    scene.environment = env;
    scene.environmentIntensity = T.env * light;
    const s1 = 0.0016 * flick(f - 3, 400);
    w.pts.forEach(({l, o}) => {
      l.intensity = (T.candela / w.pts.length) * (light + 0.012 * spark);
      l.position.set(CANDLE.x + o[0] + s1 * 1.6, CANDLE.y + o[1], 0.176 + (o[2] + 0.004) * Math.max(0.3, k));
    });
    w.hemi.intensity = T.bounce * light;
    w.wax.emissiveIntensity = 0.8 * light;
    moveCamera(camera, f, n);
    w.live.update(f, events, camera);
  }, [f, n, events, env, w, scene, camera]);
  return <primitive object={w.root} />;
};

export const CandleThree: React.FC<CandleProps> = ({texts, events}) => {
  const {width, height} = useVideoConfig();
  return (
    <AbsoluteFill style={{background: C.black}}>
      <ThreeCanvas width={width} height={height} shadows="percentage" camera={{fov: 35.05, near: 0.02, far: 20}} style={{filter: `contrast(${T.contrast})`}}
        gl={{antialias: true, toneMapping: THREE.AgXToneMapping, toneMappingExposure: T.exposure}}>
        <color attach="background" args={['#000000']} />
        <Desk events={events} />
      </ThreeCanvas>
      {texts.map((t) => <Line key={t.text} t={t} />)}
    </AbsoluteFill>
  );
};
