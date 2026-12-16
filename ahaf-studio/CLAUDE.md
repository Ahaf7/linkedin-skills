# NFQ Studio: playbook for Claude sessions

Production system for the Arabic documentary channel «نَفَقْ | NFQ» (formerly «AHAF Documentary»; the folder, CLI
and internal font names keep the old prefix on purpose). Reply to the user in Arabic and keep reports short.
Brand (official, approved 2026-12-15): `docs/brand.md`, single config `engine/src/brand.ts`. Sound: `docs/sound.md`.
Voice: `docs/voice.md`. Do not
read engine sources to make a video: `project.json` plus the CLI below are the interface.

## Make a Short (cheap path)
```bash
cd ahaf-studio && bash setup.sh                         # once per container (venv + engine deps + voice model)
# research first: projects/<slug>/research/{dossier,sources}.md (only sources actually read)
# write projects/<slug>/project.json: scenes with vowelled narration (⏸ pause marks), visual type, sfx by cue
PY=/home/user/ahaf-venv/bin/python
$PY tools/voice.py build <slug> [--scene s03]          # cached per phrase; prints CHECK for weak takes
$PY tools/ahaf.py all <slug> --preview                   # 540p: prep, render, mix, assemble, srt, qc
# look at out/contact_preview.jpg (ONE image), batch all fixes, then:
$PY tools/ahaf.py all <slug>                             # 1080p; only changed scenes re-render
$PY tools/ahaf.py cover <slug>
# all also writes publish/caption.md (caption with sources); deliver it with every video
```

## Rules that save tokens and money
- New visual type = one React component in `engine/src/scenes/`, registered in `src/Short.tsx` REGISTRY.
  Reuse `engine/src/library/*` (Figure, Harbor, Objects, Vehicles, Maps, Stage) before drawing new assets.
- Narration timing drives everything: scene length = its narration (+ `hold`), cues place animations.
- Never regenerate approved audio or assets; change one phrase and only that phrase is re-voiced.
- Same fix failing twice: stop and find the root cause.
- Names: add once to `lexicon/pronunciation.json` (screen, voice, original, asr_alias).
- No paid services, no publishing, no new brand assets without the user's approval.
- Outputs (`out/`, `audio/`, `.build/`) are git-ignored; the repo is public: never commit media or keys.
- Brand files are git-ignored (public repo): the two official originals `engine/public/brand/nfq-identity.png`
  and `nfq-outro-v2-4k.mov` (never edit, regenerate or imitate them), and everything `python tools/brandkit.py`
  derives from them (outro 16:9 / 9:16 / short, engine mezzanine, profile pictures, sound). Without them the
  outro, watermark and cover fall back to lettering; prep prints a warning.
- Any engine edit changes the engine hash and re-renders every scene (~5 min at 1080p): batch engine fixes.

## Style: Cinematic Semi-Realistic Documentary Illustration (founder, 2026-12-15; `docs/brand.md`)
- Official style, verbatim (also the style line of every image prompt): "Cinematic Semi-Realistic Documentary Illustration, highly detailed digital artwork, graphic novel aesthetics, realistic proportions, accurate historical and architectural details, recognizable real-world subjects, refined outlines, sophisticated cel shading, natural textures, cinematic lighting, and professional editorial composition. Not photorealistic, not cartoonish, not exaggerated."
- People: realistic proportions, period and work clothing, inside the illustrated plates. The `Figure` rig (EP.001 v1)
  reads as cartoon: not for new videos. Never stick figures or generic symbols.
- A real person, building, product or vehicle: find a visual reference first, extract its traits, redraw them
  in the channel style (no tracing, no copying of protected artwork). Real brand names and marks only where the
  story needs them, never implying sponsorship (founder policy). Record reference, license and what was taken in
  `docs/visual-references.md`; if no reference was reachable, say so there and do not claim a likeness.
- Detail and likeness target: the founder's reference board (`docs/brand.md` §المستوى البصري المستهدف), rendered
  in the official style above. Flat simple vectors (EP.001 v1) are below it: use illustrated scene plates animated by
  the engine, with NFQ vector overlays (numbers, maps, cards). Plates need an image model: local open model or paid
  service, each only with the founder's approval.
- Before any full render, review the model sheet (Still `Sheet`) and one tiled sheet of key frames.

## Founder rules (2026-12-15)
- After every video, a post caption with its sources (founder, 2026-12-15): fill the `caption` block in
  `project.json` (body, question, sources `[{id, name, url}]`, note, hashtags). `ahaf.py all` (or `caption`) writes
  `publish/caption.md`: YouTube with links (≤ 5000 chars) and TikTok/Reels/Instagram without links (≤ 2200). It
  refuses a scene source left uncited or a source missing from `research/sources.md`. Send it with the video.
- From the next episode (founder, 2026-12-16): never write «رسم توضيحي», «إعادة بناء توضيحية» or similar labels, on
  screen or in the caption `note`. The non-photographic drawn style already tells viewers it is not footage, so
  never use photoreal imagery that could pass as real footage. Keep «تقريبي» only on maps and estimated numbers.
- Every word on screen must be easy to read: no text over other text, no text over busy drawing (give it a plate
  or clear space), never under the captions band (y ≥ 1265) or outside the safe area. Check on the stills sheet.
- Narration: calm, confident, mature documentary Fusha (rebrand, 2026-12-15; it replaced the earlier dialect
  permission). No shouting, no horror delivery. Unhurried, reasoning delivery (founder): `tempo` 1.0 (never above
  1.06), pauses ⏸ 0.28 / ⏸⏸ 0.6. To fit the length, cut words, never speed up: Audar speaks about 1.8 words/s, so a
  95 s Short holds about 140 words before the closing. Deep documentary voice (founder, 2026-12-16: «أعمق صوت روائي
  وثائقي»): project `voice.timbre` `{"method": "psola", "f0": 100, "formant": 0.98, "range": 0.95, "warmth": 3,
  "comp": true}` deepens narrator_m1 (median ~139 → ~100 Hz) after take selection; PSOLA keeps ح خ ق clear (a
  phase-vocoder shift blurred them). After `voice.py build`, run `voice.py check <slug>`: every phrase must read
  back. Ta marbuta written with sukun (ةْ) is sakin: no audible h, no t (founder, 2026-12-16); `voice.py` handles
  the spelling and keeps the take with a breath-free ending. Link beats as reasoning (فَـ، لكِنَّ، فَكَيْفَ؟، إِذَنْ).
  Keep testing cheap ElevenLabs alternatives; buy nothing unapproved.
- Non-Arabic names of people and places are said in English: write them in Latin letters in the narration
  (Audar code-switches) and they show in Latin in the subtitles. Add them to the lexicon with an `asr_alias`.
- Shorts may run 30–115 s (founder, 2026-12-16). The story ends on a takeaway (vary it); that scene gets
  `"hold": 0.8, "fade_out": 0.5` and sfx `{"name": "nfq_breath", "cue": <last>, "off": "end0.4", "db": -24}`: a short
  held pause, a dip to black under a soft breath, so the closing is never glued to the story.
- ONE closing, never two (founder, 2026-12-16): the last scene is `visual: closing`, `narration` =
  `BRAND.sloganNarration` + ` ⏸⏸ ` + `BRAND.cta.narration` (prep warns if it differs), `"lead": 0.5, "hold": 1.2,
  "fade_out": 0.6`. The official outro plays unaltered with the slogan; on the reveal the official identity image
  (unmodified) takes the emblem's exact place and settles as the channel badge; then the question and the
  interactive request around it (comment lights up, like changes colour, subscribe turns into a ringing bell,
  follow pill with the handle `BRAND.handle` turns to «تمّت المتابعة»). Subtitles cover the request only. Sound:
  the light closing set (`docs/sound.md`), copy the sfx block of `projects/ever-given` s07. `cta-engage` and
  `outro` stay for old projects only. «بطريقة نَفَقْ» only where it fits; «بطريقة AHAF» is retired.
- Accounts: `@nfqdoc` on every platform (`BRAND.handle`); the caption ends with it.
- Thumbnails: one visual idea, one focal point, small emblem badge; never cram every identity symbol.

## Checks before delivery
`ahaf.py qc` must PASS (1080x1920, 30 fps, H.264/AAC, 30–115 s, −14 LUFS, TP ≤ −1 dBTP, no black gaps or
long silences; designed fades, `fade_out` and the closing, are exempt). Every number on screen must be in the
project's claim–evidence matrix.
