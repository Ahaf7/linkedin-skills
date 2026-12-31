import React from 'react';
import {CalculateMetadataFunction, Composition, Still, staticFile} from 'remotion';
import {loadFonts} from './theme';
import {OneScene, RenderData, Short} from './Short';
import {Cover} from './Cover';
import {Sheet} from './dev/Sheet';
import {Wide, WideProps} from './film/Wide';
import {CandleProps, CandleThree} from './film/CandleThree';
import {CandleMix} from './film/CandleMix';
import {CandleMix2} from './film/CandleMix2';
import {EndProps, FilmProps, PetrovEnd, PetrovFilm, PetrovReel, ReelProps} from './film/PetrovFilm';

loadFonts();

const fetchData = async (slug: string): Promise<RenderData> => {
  const res = await fetch(staticFile(`projects/${slug}/render.json`));
  if (!res.ok) throw new Error(`render.json missing for "${slug}": run tools/ahaf.py prep ${slug}`);
  return res.json();
};

type ShortProps = {slug: string; data?: RenderData};
type SceneProps = {slug: string; sceneId: string; data?: RenderData};

const shortMeta: CalculateMetadataFunction<ShortProps> = async ({props}) => {
  const data = await fetchData(props.slug);
  return {durationInFrames: data.total, fps: data.fps, width: data.width, height: data.height, props: {...props, data}};
};

const sceneMeta: CalculateMetadataFunction<SceneProps> = async ({props}) => {
  const data = await fetchData(props.slug);
  const s = data.scenes.find((x) => x.id === props.sceneId);
  if (!s) throw new Error(`Scene ${props.sceneId} not in ${props.slug}`);
  return {durationInFrames: s.dur, fps: data.fps, width: data.width, height: data.height, props: {...props, data}};
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="Short" component={Short} durationInFrames={300} fps={30} width={1080} height={1920}
      defaultProps={{slug: 'container-box'} as ShortProps} calculateMetadata={shortMeta} />
    <Composition id="Scene" component={OneScene} durationInFrames={150} fps={30} width={1080} height={1920}
      defaultProps={{slug: 'container-box', sceneId: 's01'} as SceneProps} calculateMetadata={sceneMeta} />
    <Composition id="Wide" component={Wide} durationInFrames={120} fps={24} width={1920} height={1080}
      defaultProps={{plate: '', fps: 24, frames: 120, texts: []} as WideProps}
      calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps})} />
    <Composition id="CandleThree" component={CandleThree} durationInFrames={132} fps={24} width={1920} height={1080}
      defaultProps={{fps: 24, frames: 132, texts: [], events: {ignite: 14, settled: 44}} as CandleProps}
      calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps})} />
    <Composition id="CandleMix" component={CandleMix} durationInFrames={132} fps={24} width={1920} height={1080}
      defaultProps={{fps: 24, frames: 132, texts: [], events: {ignite: 14, settled: 44}} as CandleProps}
      calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps})} />
    <Composition id="CandleMix2" component={CandleMix2} durationInFrames={132} fps={24} width={1920} height={1080}
      defaultProps={{fps: 24, frames: 132, texts: [], events: {ignite: 14, settled: 44}} as CandleProps}
      calculateMetadata={({props}) => ({durationInFrames: props.frames, fps: props.fps})} />
    <Composition id="PetrovFilm" component={PetrovFilm} durationInFrames={344} fps={30} width={1080} height={1920}
      defaultProps={{video: 'projects/petrov/film/open.mp4', frames: 344, words: [], lines: []} as FilmProps} calculateMetadata={({props}) => ({durationInFrames: props.frames})} />
    <Composition id="PetrovEnd" component={PetrovEnd} durationInFrames={243} fps={30} width={1080} height={1920}
      defaultProps={{video: 'projects/petrov/film/end.mp4', logo: null, cues: [2, 55, 111], frames: 243, lead: 64, lines: []} as EndProps} calculateMetadata={({props}) => ({durationInFrames: props.frames})} />
    <Composition id="PetrovReel" component={PetrovReel} durationInFrames={1798} fps={30} width={1080} height={1920}
      defaultProps={{video: 'projects/petrov/film/reel.mp4', logo: null, cues: [2, 55, 111], lead: 64, endFrom: 1555, frames: 1798, words: [], lines: [], endLines: []} as ReelProps} calculateMetadata={({props}) => ({durationInFrames: props.frames})} />
    <Still id="Cover" component={Cover} width={1080} height={1920} defaultProps={{slug: 'container-box'}} />
    <Still id="Sheet" component={Sheet} width={1080} height={1920} defaultProps={{page: 0}} />
  </>
);
