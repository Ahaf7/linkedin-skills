// EP.005, second picture (founder, 2026-12-30): the film itself is made in three-d/petrov_film.py + tools/film.py. Here only
// what belongs to NFQ lies over it: one key word where the shot needs it, and the end card with the original channel image.
import React from 'react';
import {AbsoluteFill, Audio, Img, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {C, FONT, NUM2, TITLE2} from '../theme';
import {easeOut, tw} from '../lib/anim';

export type Word = {t: string; from: number; to: number; y: number; size: number; num?: boolean; gold?: boolean};
export type FilmProps = {video: string; audio?: string; frames: number; words: Word[]};

export const PetrovFilm: React.FC<FilmProps> = ({video, audio, words}) => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <OffthreadVideo src={staticFile(video)} muted />
      {words.filter((w) => f >= w.from && f < w.to).map((w) => (
        <React.Fragment key={w.t + w.from}>
          <AbsoluteFill style={{opacity: tw(f, [w.from, w.from + 6], [0, 1]), background: `radial-gradient(62% 13% at 50% ${(w.y / 19.2).toFixed(1)}%, rgba(3,5,8,.62) 0%, rgba(3,5,8,0) 100%)`}} />
          <div style={{...(w.num ? NUM2 : TITLE2), position: 'absolute', left: 540, top: w.y, translate: '-50% -50%', whiteSpace: 'nowrap', direction: 'rtl', fontSize: w.size,
            color: w.gold ? C.gold : C.ivory, opacity: tw(f, [w.from, w.from + 5], [0, 1], easeOut)}}>{w.t}</div>
        </React.Fragment>
      ))}
      {audio && <Audio src={staticFile(audio)} />}
    </AbsoluteFill>
  );
};

export type EndProps = {video: string; audio?: string; logo: string | null; cues: number[]; frames: number};
const LINES = ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكَّلتْ عالمنا الحالي.'];
const D = 860;
// the channel image is shown as it is: its bronze ring (centre 622, 616.5, radius 621 of 1254 px) is the edge of the circle
const RING = {x: 622, y: 616.5, r: 621, size: 1254}, KS = D / (2 * RING.r);

export const PetrovEnd: React.FC<EndProps> = ({video, audio, logo, cues, frames}) => {
  const f = useCurrentFrame();
  const follow = cues[2] + 26;
  return (
    <AbsoluteFill style={{background: '#000', opacity: tw(f, [frames - 8, frames - 1], [1, 0])}}>
      <OffthreadVideo src={staticFile(video)} muted />
      <div style={{position: 'absolute', left: 540 - D / 2, top: 150, width: D, height: D, borderRadius: '50%', overflow: 'hidden', background: '#000', boxShadow: '0 30px 90px rgba(0,0,0,.75)',
        opacity: tw(f, [0, 7], [0, 1], easeOut)}}>
        {logo
          ? <Img src={staticFile(logo)} style={{position: 'absolute', width: RING.size * KS, height: RING.size * KS, left: (RING.r - RING.x) * KS, top: (RING.r - RING.y) * KS}} />
          : <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: '50%', border: '5px dashed rgba(238,228,206,.55)', background: 'rgba(5,8,12,.72)', display: 'flex', alignItems: 'center',
              justifyContent: 'center', textAlign: 'center', direction: 'rtl', fontFamily: FONT.arabic, fontWeight: 600, fontSize: 50, lineHeight: 1.5, color: 'rgba(238,228,206,.8)'}}>مكان صورة القناة الأصلية<br />بانتظار الملف</div>}
      </div>
      <div style={{...TITLE2, position: 'absolute', top: 1062, width: '100%', textAlign: 'center', direction: 'rtl', lineHeight: 1.34}}>
        {LINES.map((l, i) => (
          <div key={i} style={{fontSize: i ? 66 : 76, color: i ? C.ivory : C.gold, opacity: tw(f, [cues[i] - 2, cues[i] + 8], [0, 1], easeOut)}}>{l}</div>
        ))}
      </div>
      <div style={{...TITLE2, position: 'absolute', top: 1396, width: '100%', textAlign: 'center', direction: 'rtl', fontSize: 58, color: C.ivory, opacity: tw(f, [follow, follow + 9], [0, 1], easeOut)}}>
        تابع نَفَقْ <span style={{direction: 'ltr', unicodeBidi: 'isolate', fontFamily: FONT.latin, fontWeight: 600, color: C.gold}}>@nfqdoc</span>
      </div>
      {audio && <Audio src={staticFile(audio)} />}
    </AbsoluteFill>
  );
};
