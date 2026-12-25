// 16:9 shot: a Blender plate under Arabic text. Both read projects/<slug>/shot.json, so a text or sound event sits on the
// same frame as the action in the 3D scene. Written by tools/shot.py; see .claude/skills/reel-studio/SKILL.md.
import React from 'react';
import {AbsoluteFill, Easing, OffthreadVideo, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {C, TITLE2} from '../theme';

export type WideText = {text: string; gold?: string; in: number; out: number; y: number; size?: number};
export type WideProps = {plate: string; fps: number; frames: number; texts: WideText[]};

const clamp = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;

export const Line: React.FC<{t: WideText}> = ({t}) => {
  const f = useCurrentFrame();
  const a = interpolate(f, [t.in, t.in + 16], [0, 1], {...clamp, easing: Easing.bezier(0.16, 1, 0.3, 1)});
  const b = interpolate(f, [t.out - 10, t.out], [1, 0], clamp);
  const i = t.gold ? t.text.indexOf(t.gold) : -1; // whole words only: Arabic letters are never split between elements
  return (
    <div style={{...TITLE2, position: 'absolute', left: 120, right: 120, top: `${t.y * 100}%`, textAlign: 'center',
      fontSize: t.size ?? 84, opacity: a * b, translate: `0px ${(1 - a) * 18}px`, filter: `blur(${(1 - a) * 6}px)`}}>
      {i < 0 ? t.text : <>{t.text.slice(0, i)}<span style={{color: C.gold}}>{t.gold}</span>{t.text.slice(i + t.gold!.length)}</>}
    </div>
  );
};

export const Wide: React.FC<WideProps> = ({plate, texts}) => (
  <AbsoluteFill style={{background: C.black}}>
    {plate ? <OffthreadVideo src={staticFile(plate)} muted style={{width: '100%', height: '100%'}} /> : null}
    {texts.map((t) => <Line key={t.text} t={t} />)}
  </AbsoluteFill>
);
