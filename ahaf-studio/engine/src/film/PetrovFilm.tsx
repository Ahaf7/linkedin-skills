// EP.005, second picture (founder, 2026-12-30): the film itself is made in three-d/petrov_film.py + tools/film.py. Here only
// what belongs to NFQ lies over it: the spoken text, the Arabic of what the Soviet screens say, and the way into the channel image.
import React from 'react';
import {AbsoluteFill, Audio, Easing, Img, OffthreadVideo, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {C, FONT, NUM2, TITLE2} from '../theme';
import {easeOut, tw} from '../lib/anim';
import {FollowMark} from '../library/ClosingShort';

export type Word = {t: string; from: number; to: number; y: number; size: number; num?: boolean; gold?: boolean};
/** One spoken phrase. A word between asterisks is the one that carries the meaning: pale gold. */
export type Line = {t: string; from: number; to: number; end: number; size?: number; y?: number};
export type FilmProps = {video: string; audio?: string; frames: number; words: Word[]; lines: Line[]};

const SAY_Y = 318;
/** What is being said, word by word, in one fixed place at the top: clear of the subject and of the apps' own buttons.
 *  `y` moves a line to the dark lower part when lettering in the picture (the red board, the clock's numerals) stands in that place. */
const Spoken: React.FC<{lines: Line[]}> = ({lines}) => {
  const f = useCurrentFrame();
  const l = lines.find((x) => f >= x.from && f < x.end);
  if (!l) return null;
  const y = l.y ?? SAY_Y;
  const w = l.t.split(' '), len = w.map((x) => x.replace(/[*،.؟:]/g, '').length + 1), sum = len.reduce((a, b) => a + b, 0);
  let at = 0;
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{opacity: tw(f, [l.from, l.from + 5], [0, 1]), background: `radial-gradient(75% 11% at 50% ${(y / 19.2).toFixed(1)}%, rgba(3,5,8,.72) 0%, rgba(3,5,8,.42) 55%, rgba(3,5,8,0) 100%)`}} />
      <div style={{...NUM2, position: 'absolute', left: 540, top: y, translate: '-50% -50%', width: 940, textAlign: 'center', direction: 'rtl', fontSize: l.size ?? 92, lineHeight: 1.3}}>
        {w.map((x, i) => {
          const t0 = l.from + (at / sum) * (l.to - l.from) - 1;
          at += len[i];
          const key = x.includes('*');
          return <span key={i} style={{color: key ? C.gold : C.ivory, opacity: tw(f, [t0, t0 + 4], [0, 1], easeOut)}}>{x.replace(/[*]/g, '')}{i < w.length - 1 ? ' ' : ''}</span>;
        })}
      </div>
    </AbsoluteFill>
  );
};

export const PetrovFilm: React.FC<FilmProps> = ({video, audio, words, lines}) => {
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
      <Spoken lines={lines} />
      {audio && <Audio src={staticFile(audio)} />}
    </AbsoluteFill>
  );
};

export type EndProps = {video: string; audio?: string; logo: string | null; cues: number[]; frames: number; lead: number; lines: Line[]; startFrom?: number};
const SLOGAN = ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكّلتْ عالمَنا الحالي.'];
const D = 860;
// the channel image is shown as it is: its bronze ring (centre 622, 616.5, radius 621 of 1254 px) is the edge of the circle
const RING = {x: 622, y: 616.5, r: 621, size: 1254}, KS = D / (2 * RING.r);

// Question, the channel image, the whole official slogan as it is spoken, then the follow mark whose + turns into a check, and the handle (founder, 2027-01-01); nothing else.
// The way into the identity: the screen is switched off, its last point of light becomes the light at the end of the tunnel in the
// channel image, and the camera backs out of that tunnel until the whole image stands there. Only size and place change, never a pixel's colour.
const LIGHT = {x: 705, y: 662}, FIN = {x: 540 - D / 2 + (LIGHT.x - RING.x + RING.r) * KS, y: 150 + (LIGHT.y - RING.y + RING.r) * KS};

export const PetrovEnd: React.FC<EndProps> = ({video, audio, logo, cues, lead, lines, startFrom}) => {
  const f = useCurrentFrame() - lead;
  const u = tw(f, [-6, 9], [0, 1], Easing.bezier(0.45, 0, 0.12, 1)), k = Math.exp(Math.log(10) * (1 - u));
  const px = 540 + (FIN.x - 540) * u, py = 960 + (FIN.y - 960) * u;
  return (
    <AbsoluteFill style={{background: '#000'}}>
      <OffthreadVideo src={staticFile(video)} startFrom={startFrom} muted />
      <AbsoluteFill style={{background: '#030507', opacity: tw(f, [-2, 4], [0, 0.86])}} />
      <div style={{position: 'absolute', left: 540 - D / 2, top: 150, transformOrigin: `${FIN.x - 540 + D / 2}px ${FIN.y - 150}px`, transform: `translate(${px - FIN.x}px, ${py - FIN.y}px) scale(${k})`, width: D, height: D, borderRadius: '50%', overflow: 'hidden', background: '#000', boxShadow: '0 30px 90px rgba(0,0,0,.75)',
        opacity: tw(f, [-6, -2], [0, 1])}}>
        {logo
          ? <Img src={staticFile(logo)} style={{position: 'absolute', width: RING.size * KS, height: RING.size * KS, left: (RING.r - RING.x) * KS, top: (RING.r - RING.y) * KS}} />
          : <div style={{width: '100%', height: '100%', boxSizing: 'border-box', borderRadius: '50%', border: '5px dashed rgba(238,228,206,.55)', background: 'rgba(5,8,12,.72)', display: 'flex', alignItems: 'center',
              justifyContent: 'center', textAlign: 'center', direction: 'rtl', fontFamily: FONT.arabic, fontWeight: 600, fontSize: 50, lineHeight: 1.5, color: 'rgba(238,228,206,.8)'}}>مكان صورة القناة الأصلية<br />بانتظار الملف</div>}
      </div>
      {SLOGAN.map((t, i) => (
        <div key={i} style={{...TITLE2, position: 'absolute', top: [1066, 1208, 1306][i], width: '100%', textAlign: 'center', direction: 'rtl', lineHeight: 1.34, fontSize: i ? 76 : 104, color: i ? C.ivory : C.gold, opacity: tw(f, [cues[i], cues[i] + 6], [0, 1], easeOut)}}>{t}</div>
      ))}
      <FollowMark at={lead + cues[3]} y={1412} handleY={1512} check handleStyle={{fontWeight: 600, fontSize: 60, letterSpacing: 0, color: C.ivory, textShadow: '0 3px 14px rgba(0,0,0,.8)'}} />
      <Spoken lines={lines} />
      {audio && <Audio src={staticFile(audio)} />}
    </AbsoluteFill>
  );
};

export type ReelProps = {video: string; audio?: string; logo: string | null; cues: number[]; lead: number; endFrom: number; frames: number; words: Word[]; lines: Line[]; endLines: Line[]};
/** The whole reel: the story up to the question, then the screen that is switched off and the way into the identity. One picture, one mix. */
export const PetrovReel: React.FC<ReelProps> = ({video, audio, logo, cues, lead, endFrom, frames, words, lines, endLines}) => (
  <AbsoluteFill style={{background: '#000'}}>
    <Sequence durationInFrames={endFrom}><PetrovFilm video={video} frames={endFrom} words={words} lines={lines} /></Sequence>
    <Sequence from={endFrom}><PetrovEnd video={video} startFrom={endFrom} logo={logo} cues={cues} frames={frames - endFrom} lead={lead} lines={endLines} /></Sequence>
    {audio && <Audio src={staticFile(audio)} />}
  </AbsoluteFill>
);

/** Cover: one frame of the film with the title over the officer's dark back. */
export const PetrovCoverArt: React.FC = () => (
  <AbsoluteFill style={{background: '#000'}}>
    <Img src={staticFile('projects/petrov/film/cover_bg.jpg')} style={{width: 1080, height: 1920}} />
    <AbsoluteFill style={{background: 'radial-gradient(80% 17% at 50% 71%, rgba(3,5,8,.80) 0%, rgba(3,5,8,.45) 55%, rgba(3,5,8,0) 100%)'}} />
    <div style={{...TITLE2, position: 'absolute', top: 1190, width: '100%', textAlign: 'center', direction: 'rtl', lineHeight: 1.22}}>
      <div style={{fontSize: 150, color: C.ivory}}>لم يصدّق</div>
      <div style={{fontSize: 184, color: C.gold}}>الشاشة</div>
    </div>
  </AbsoluteFill>
);
