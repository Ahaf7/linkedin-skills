// The whole Short (for Studio preview) and a single scene (for per-scene rendering).
import React from 'react';
import {AbsoluteFill, Sequence, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {Audio} from '@remotion/media';
import {Captions, Cue, Grade, Watermark} from './library/Stage';
import {ObjectReveal, CrowdLabor, CharacterMemory, LiftIdea} from './scenes/Story1';
import {Blueprint, MapRoute, BarCompare, DocumentGlobal} from './scenes/Story2';
import {SizeCompare, GlobeNetwork, Cta, Outro} from './scenes/Story3';
import {CanalHook, ShipGrowth, ChokepointMap, CanalGrounding, SupplyDomino, ParadoxFunnel, CtaQuestion} from './scenes/Ep001';
import {D7Hook, D7Map, D7Layers, D7Office, D7Guide, D7GuideClose, D7Geologist, D7Strike, D7Valve, D7Legacy, D7Question} from './scenes/Ep002';
import {EgGrounding3D} from './scenes/Plate3D';
import {CsAnchor, CsHook, CsLength, CsMatsu, CsRepair, CsWait, CsWorld} from './scenes/Ep003';
import {Gps2016, GpsCost, GpsCut, GpsFix, GpsHome, GpsHook, GpsQuestion, GpsSky, GpsSync} from './scenes/Ep004';
import {PtAlarm, PtChain, PtCheck, PtDecision, PtDoubt, PtHook, PtMan, PtNuance, PtQuestion, PtReveal, PtWait} from './scenes/Ep005';
import {EgDelayDiagram, EgGrounding3DV2} from './scenes/TypeTest';
import {ClosingFollow} from './library/ClosingFollow';
import {ClosingShort} from './library/ClosingShort';
import {ClosingQuestion} from './library/ClosingQuestion';
import {ClosingSlogan} from './library/ClosingSlogan';
import {EngageCta} from './library/Engage';
import {Closing} from './library/Closing';
import type {SceneProps} from './scenes/types';

/** visual type (project.json) -> scene component. New visual types are added here once and reused. */
export const REGISTRY: Record<string, React.FC<SceneProps>> = {
  'object-reveal': ObjectReveal,
  'crowd-labor': CrowdLabor,
  'character-memory': CharacterMemory,
  'lift-idea': LiftIdea,
  blueprint: Blueprint,
  'map-route': MapRoute,
  'bar-compare': BarCompare,
  'document-global': DocumentGlobal,
  'size-compare': SizeCompare,
  'globe-network': GlobeNetwork,
  cta: Cta,
  'canal-hook': CanalHook,
  'ship-growth': ShipGrowth,
  'chokepoint-map': ChokepointMap,
  'canal-grounding': CanalGrounding,
  'eg-grounding-3d': EgGrounding3D,
  'eg-grounding-3d-v2': EgGrounding3DV2,
  'eg-delay-diagram': EgDelayDiagram, // 3D test shot (founder's 3D directive §12)
  'supply-domino': SupplyDomino,
  'paradox-funnel': ParadoxFunnel,
  'cta-question': CtaQuestion,
  'cta-engage': EngageCta,
  outro: Outro,
  closing: Closing,
  'closing-follow': ClosingFollow,
  'closing-short': ClosingShort,
  'closing-question': ClosingQuestion, // outro of EP.003: question -> logo -> slogan -> follow
  'closing-slogan': ClosingSlogan, // THE outro from EP.004: identity -> slogan -> follow ✓ (question ends the story)
  'd7-hook': D7Hook,
  'd7-map': D7Map,
  'd7-layers': D7Layers,
  'd7-office': D7Office,
  'd7-geologist': D7Geologist,
  'd7-strike': D7Strike,
  'd7-valve': D7Valve,
  'd7-legacy': D7Legacy,
  'd7-guide': D7Guide,
  'd7-guide-close': D7GuideClose,
  'd7-question': D7Question,
  'cs-hook': CsHook, // EP.003 subsea cables
  'cs-world': CsWorld,
  'cs-length': CsLength,
  'cs-matsu': CsMatsu,
  'cs-wait': CsWait,
  'cs-repair': CsRepair,
  'cs-anchor': CsAnchor,
  'gps-hook': GpsHook, // EP.004 GPS
  'gps-sky': GpsSky,
  'gps-fix': GpsFix,
  'gps-sync': GpsSync,
  'gps-2016': Gps2016,
  'gps-cut': GpsCut,
  'gps-cost': GpsCost,
  'gps-home': GpsHome,
  'gps-question': GpsQuestion,
  'pt-hook': PtHook, // EP.005 Petrov
  'pt-alarm': PtAlarm,
  'pt-man': PtMan,
  'pt-chain': PtChain,
  'pt-check': PtCheck,
  'pt-doubt': PtDoubt,
  'pt-decision': PtDecision,
  'pt-wait': PtWait,
  'pt-reveal': PtReveal,
  'pt-nuance': PtNuance,
  'pt-question': PtQuestion,
};

export type RenderScene = {
  id: string; visual: string; from: number; dur: number; cues: Cue[];
  onscreen?: {text: string; cue?: number}[]; captions: boolean; watermark: boolean; darkMark?: boolean;
  captionsFrom?: number; // first cue to subtitle (the closing: the request only)
  captionStyle?: 'band' | 'outline' | 'v2'; // project.json caption_style: the founder's choice of subtitle look
  captionGold?: string[]; // project.json caption_gold: key words in aged gold (type v2)
  fromStill?: string; // project.json from_still: picture the scene opens on (scene-to-diagram transition)
  captionY?: number; // subtitle top (project.json caption_y) where the default band crosses a drawing
  captionTone?: 'light' | 'dark' | ('light' | 'dark')[]; // subtitle ink for the scene's backdrop (project.json caption_tone)
  fadeOut?: number; // frames: dip to black at the scene end (the pause before the closing)
  plate?: string; // 3D plate video in public/ (Blender, three-d/render.py); its own camera moves, so no 2D drift
};
export type Brand = {logo?: string; outro?: string}; // paths in public/ (git-ignored brand files; absent on a fresh clone)
export type RenderData = {slug: string; fps: number; width: number; height: number; total: number; audio?: string; brand?: Brand; scenes: RenderScene[]};

export const SceneView: React.FC<{s: RenderScene; brand?: Brand}> = ({s, brand}) => {
  const Comp = REGISTRY[s.visual];
  if (!Comp) throw new Error(`Unknown visual type "${s.visual}" in scene ${s.id}`);
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <Grade dur={s.dur} drift={!s.plate && !['outro', 'closing', 'closing-follow', 'closing-short', 'closing-question', 'closing-slogan'].includes(s.visual)}>
        <Comp cues={s.cues} dur={s.dur} onscreen={s.onscreen} brand={brand} plate={s.plate} fromStill={s.fromStill} />
      </Grade>
      {s.watermark && <Watermark dark={s.darkMark} logo={brand?.logo} />}
      {s.captions && <Captions cues={s.cues.slice(s.captionsFrom ?? 0)} tone={s.captionTone} look={s.captionStyle} gold={s.captionGold} y={s.captionY ?? undefined} />}
      {s.fadeOut ? <FadeOut dur={s.dur} n={s.fadeOut} /> : null}
    </AbsoluteFill>
  );
};

const FadeOut: React.FC<{dur: number; n: number}> = ({dur, n}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [dur - n, dur - 1], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return o > 0 ? <AbsoluteFill style={{background: '#000', opacity: o}} /> : null;
};

export const Short: React.FC<{slug: string; data?: RenderData}> = ({data}) => {
  if (!data) return null;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      {data.scenes.map((s) => (
        <Sequence key={s.id} from={s.from} durationInFrames={s.dur} name={s.id}>
          <SceneView s={s} brand={data.brand} />
        </Sequence>
      ))}
      {data.audio && <Audio src={staticFile(data.audio)} />}
    </AbsoluteFill>
  );
};

export const OneScene: React.FC<{slug: string; sceneId: string; data?: RenderData}> = ({sceneId, data}) => {
  const s = data?.scenes.find((x) => x.id === sceneId);
  return s ? <SceneView s={s} brand={data?.brand} /> : null;
};
