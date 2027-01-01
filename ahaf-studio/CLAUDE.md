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
- A sound that runs over cuts: sfx `"until": {"scene": "s07", "cue": 1, "off": -0.5}` (generated to length, stops dead there).
- Voice and Blender together starve each other (4 cores): finish `voice.py build` first, then render plates.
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

## Founder's hybrid visual directive (2026-12-18): `docs/hybrid-style.md`, it wins over everything below
Full text verbatim and what changed there. Golden rule: Story first, clarity second, visual impact third, production
efficiency always. Every scene earns its place; every extra cost must buy something the viewer feels.
- **Style:** Cinematic Hybrid Documentary Animation: about 65% cinematic 2D motion graphics (maps, numbers, timelines,
  documents, concepts), 25% 2.5D parallax (places, people, historical scenes), 10% selective 3D (only when 2D/2.5D
  cannot carry the same meaning; ask the four questions of §4; pick the lighter technique on your own). One visual
  world across techniques: same grade, light, grain, type, camera curves, sound. Smart transitions (map-to-scene,
  scene-to-diagram, match cut).
- **Readability first:** on-screen text sits in a dark contrasting band (`BAND` in `theme.ts`, ivory ink) or, for
  titles and numbers, straight on the picture over a soft scrim with a thin edge and a soft shadow; large on a phone,
  away from edges and platform buttons.
- **Type (approved 2026-12-18, `docs/brand.md` §الخطوط المعتمدة):** Reem Kufi Bold titles (`FONT.display`, `TITLE2`),
  El Messiri SemiBold subtitles (`FONT.arabic`, `caption_style` "v2" is the default), El Messiri Bold numbers, dates
  and statistics (`NUM2`), Aref Ruqaa only for manuscripts, letters and historical quotes. Warm ivory, never pure white;
  one key phrase per line in aged gold (`caption_gold`, matched on the subtitle text after digits); calm title reveals.
  Sample: `projects/type-test` (`scenes/TypeTest.tsx`).
- **Numbers are written as digits** (2021, 300) though spoken in words: `prep` rewrites the subtitles and prints each
  change; «واحد/اثنان» stay words, lone خمس/تسع/عشر are kept and reported. **Attributions** («حسب هيئة…») come in about
  1 s after the subtitle line they sit with, smaller than it. **Drawn colours are muted** (`mute()` in `theme.ts` and
  in `three-d/nfq3d/materials.py`); 3D sand one step darker and warmer, to sit with the 2D maps. **First 3 s:** the hook
  as text (a question, no unsourced claim) and a sound from frame 0.
- **Reels, founder 2026-12-31 (EP.005):** a missile is shown by a clear missile symbol, but drawn by the period screen itself (glow, scan
  lines, glass), never pasted over the picture; all spoken words are written on screen in sync (`Spoken`), key word pale gold; each spoken
  idea has an audible matching sound under the voice; the story leads into the identity through a designed transition, never a plain cut.
  Style approved from the opening and end («حلو», 2026-12-31). Pipeline, for a filmed place without footage: `three-d/petrov_film.py` renders
  each camera once as layers x light groups (~5 min each), `tools/film.py` moves camera, focus, lamps and screens over them (~0.45 s/frame;
  `--still f,f` gives a review sheet), `tools/petrov_sound.py` mixes, Remotion `PetrovReel` adds text and identity (`film_reel.json`).
- **No static hand hovering over an object (founder, 2027-01-01, EP.005 «لا»):** a decision is shown by an action that changes something in the
  picture. There a pencil crosses the word out (`look_no` in `tools/film.py`, `strike` in `petrov_more.py`). EP.005 v7 is the approved version.
- **Repair round, founder 2026-12-31 (EP.005 v4), rules for every reel:** 1080x1920 at 30 fps; 50-55 s with the closing inside; the closing takes 3 s at
  most (question, channel image, slogan, handle, nothing else; **EP.005 v5, founder 2027-01-01: the ending is to be complete**, so the full official
  slogan is spoken and written there and the follow mark's + turns into ✓ after it, 7.8 s, 58.2 s in all: never cut the slogan to its first half or drop the mark); a clock on screen sounds like a real clock; no view is shown again unless it brings new information (his back twice, the
  phone three times at most); a fact or an open question every 5-7 s; every object fits its year. The full tracked text stays on screen.
  **Mix by hand:** a fixed gain for each phrase, drawn curves for the room, more than 1 s of near silence before the decision, then one single gain
  for the whole mix; never `loudnorm`, never a compressor; loudness range 6 LU or more. One time map (`tools/petrov_time.py`) moves voice, picture,
  sound and captions together. Period props: `three-d/petrov_more.py`; procedural skin: `three-d/petrov_skin.py`; aged plastic: `Kit.aged`.
- **No icons, stickers or floating symbols; every idea is a real thing in the scene** (founder, second EP.005 review, 2026-12-30:
  «كل معنى يظهر كشيء حقيقي داخل العالم، لا كرمز فوقه»; replaces the icon rule of the same day). A picture change about every 2 s
  comes from framing, focus, light or new information inside the shot. Text is one NFQ key word over the film, never the film itself.
- **Sound only from causes in the picture** (same review): a quiet room bed, each object at its own distance and echo, silence
  before the decision; no whoosh, pop, ding or boom, no sample repeated at the same strength. EP.005: `tools/petrov_sound.py`.
- **Approval gate** (same review): send the first 10 s in final quality with the end card and wait before the full render.
- **Alarms are heard once and briefly**, never looped or brought back under speech (same review: «مزعج خصوصًا بعدما يتكرر»).
- **Period objects at true size and from a source** (same review): find a written or pictured description of the place before
  modelling it; an object no source mentions is left out.
- **Render cap:** a whole episode renders in 2 h at most on this machine (3D Cycles 26.6 s/frame, Eevee slower here,
  2D 0.07 s/frame). Over it: swap the heaviest shots for a lighter style without asking, and say so in the report.
- **Before each episode:** the scene plan (§9): a `plan` block per scene (goal, technique, why, transition, lighter way);
  `ahaf.py docs` writes it into `storyboard.md` with the estimated render cost and the cap check. **After:** a short
  report: where 3D was used and why, actual render time, shots replaced for the cap.
- **Licences:** every asset, model, texture and music licensed for commercial use or our own, logged with source and
  licence in `projects/<slug>/assets.md`.
- **Outro from EP.004, OFFICIAL for every coming episode (founder, 2026-12-22: «اعتمدي هذا التوجّه رسميًا لحلقات نَفَقْ
  القادمة»):** the discussion question is part of the narration (the story's last scene, spoken, on screen, outside the
  outro), then a short cinematic pause of 0.3-0.5 s (that scene's `hold`, no fade to black), then the outro, 5-6 s:
  identity image, the slogan spoken (approved EP.001 takes), the follow mark whose + turns into ✓. If the slogan leaves
  no room within 6 s (it does: 5.2 s), «تابع نَفَق» is shown, not spoken. Visual `closing-slogan`, narration
  `BRAND.endSloganNarration` with `"pick": [3, 3, 1]`, `pause` ⏸ 0.18; `qc`: outro <= 6 s, pause 0.3-0.5 s. Cinematic
  effects only, NO music (no `nfq_underscore`, no `nfq_closing_bed`: they are tonal); bed `room_tone`, running on under
  the outro. The outro's look and motion are fixed (`library/ClosingSlogan.tsx`); the transition INTO it changes with
  each topic and must flow from the story (it lands on the empty bronze ring at `RING`). Natural voice and production
  quality come before literal seconds when they clash (founder). Copy `projects/gps` (last two scenes).
- **Length** 45-60 s with the outro, about 100-130 narration words. **EP.003 v2 only (superseded by the item above).
  Outro**, fixed order: a discussion question
  on the topic, then the logo (official identity, tunnel inside the fa), then **the slogan** «لكلِّ قصةٍ رواية، وهنا
  ستجدُ رواياتٍ شكّلتْ عالمَنا الحالي.» (founder 2026-12-21: «المفروض يطلع بالخاتمة بعد سؤال النقاش وقبل طلب المتابعة…
  عادي لو وصل دقيقة كاملة»), then ONE follow request; a short gap before it. About 10-11 s (`qc` limit 11 s), the whole
  video still at most 60 s. Visual `closing-question` (from EP.003): narration
  `<question>؟ ⏸⏸ BRAND.endSloganNarration ⏸ BRAND.endFollowNarration` with `"pick": [<q>, 3, 3, 1, <follow>]` (the
  slogan's takes approved in EP.001), the question in `onscreen[0]` (`\n` between its lines), `captions: false`; copy
  `projects/subsea-cables` s07 (hold, fade, breath) + s08.
- **Names:** on screen in Arabic, the English in parentheses at the first appearance only, spoken correctly. **Maps:**
  place names in Arabic, unless the map is an original document shown as it is.

## Reel Studio method + Blender-Remotion link (founder, 2026-12-25)
Skill `.claude/skills/reel-studio/SKILL.md`: read it before planning or reviewing any film scene. Scene plan by meaning, one
action per shot, cue on the spoken word, hold, look at real frames. One 16:9 shot = `projects/<slug>/shot.json` + one Blender
scene; `tools/shot.py <slug>` runs Blender, Remotion, sound and checks on shared `events`. The Reel Studio app itself is
Windows-only and is not installed. Example: `projects/link-test`.

## Approved look for 3D shots: the mix (founder, 2026-12-25, «نعم» to `projects/candle-mix2`)
Three.js wood and material detail + Blender light, flame, motion and shadows + Remotion text. Reference: `projects/candle-mix2`.
- `three-d/bake.py` computes the light once in Blender (about 4 min here) with Blender's own colour table; `CandleMix2.tsx`
  projects it on the exact geometry and moves camera, flame and shadows live (31 s for 5.5 s of 1080p). Shadows sway by
  blending two baked lamp positions. `tools/shot.py candle-mix2` runs it all.
- Use it where the camera stays near one view and only light moves. A moving object, a big camera turn or a moved lamp needs a
  new bake or a full Blender render. No depth of field yet; people, fog and cloth are untested.
- Reusable form (EP.005): `library/BakedRoom.tsx` + a room script such as `three-d/petrov_room.py` (light groups × room/foreground
  per camera, alpha kept). `mode="3d"` travels through the geometry, `mode="25d"` moves the same two layers as flat pictures (cheap).
- It is the look of 3D shots, not a reason for more 3D: the hybrid directive's shares, type and labels rules stay.
- Only in scenes that need it, never all of them (founder, 2026-12-25: «في المشاهد التي تستلزم وليس كلها», said of the film in
  production). Coming scenes only; nothing approved is redone; show the founder one shot first.

## Motion and Three.js skills (founder's request, 2026-12-25)
Unmodified MIT copies in `.claude/skills/`: `motion-design` (LottieFiles, commit d77a9fc8) and 18 `threejs-*`
(CloudAI-X, commit 9dd1234d, for three.js r188). NFQ rules and `reel-studio` win over them. For NFQ:
- `motion-design`: use its easing, weight, staging and layering. Its durations are for app UI, too short for film; ignore
  Playful/Energetic overshoot. Never suggest or connect its Creator MCP (external service): Remotion renders our files.
- `threejs-*`: in Remotion every motion comes from `useCurrentFrame()` inside `<ThreeCanvas>` (`@remotion/three`); never
  `useFrame`, `setAnimationLoop`, clocks or CSS, which break frame-by-frame renders. Packages are in the engine.
  Older comparison shots, NOT approved looks: `projects/link-test`, `candle-three`, `candle-mix`.
- Blender stays the tool for realistic hero shots; Three.js is for lighter 3D that has to live inside the Remotion scene.

## YouTube helper skills `yt-*` (installed 2026-12-23, founder: «ثبتيها في مشروع نفق بس الكومنتات لا تتدخلي فيها»)
Eleven skills in `.claude/skills/` from github.com/pedrambuilds/youtube-agent-skill (MIT, licence in each folder):
title, seo, script, hook, thumb, shorts, human, retention, stats, ideas, plan. Their files: `youtube/channel.md`,
`youtube/voice.md` (committed); Studio numbers (`retention-notes.md`, `stats/`, `plan.md`) are git-ignored.
- **Founder's goal: scripts and titles** («هدفي من المهارة السكريبتات والعناوين المناسبة… لا اريده ان يكون سيئًا»):
  `yt-script` (with `yt-hook`) and `yt-title` join the episode workflow, under this playbook. Every other `yt-*`
  skill only after asking the founder («وراجعيني في بقية المواضيع»); each of their SKILL.md files says so.
- **Comments are the founder's:** `yt-reply` is NOT installed; no skill or session reads, drafts, replies to,
  hearts, hides or deletes comments on NFQ videos.
- This playbook wins over them: 5 hashtags (not 3), `short_title` ≤ 45 chars, names, length, the outro, no
  publishing. Chapters (`yt-seo`) are for long videos only. For Arabic prose use `humanizer-ar-msa`; `yt-human`
  only strips marks (patched: Arabic comma «،» for a dash).
- retention, stats, ideas and plan need Claude in Chrome on the founder's computer, read-only in Studio.
- Local edits: paths point at `ahaf-studio/`; `yt-retention/retention.py` writes `youtube/retention-notes.md`;
  `yt-human/humanizer.py` Arabic comma. `yt-thumb` cannot draw Arabic without Chrome (ffmpeg fallback).

## Cinematic 3D production (founder's directive, 2026-12-17): `docs/3d-system.md`
Tools, environment audit and 3D shot standards there. **Superseded in scope by the hybrid directive (above): 3D is
selective, not every scene.** Test shot and measured comparison: `projects/ever-given-3d/comparison.md`.
- Stack (measured, no GPU here): Blender 5.3 as a Python module (`bpy`, `bash three-d/setup.sh`, venv
  `/home/user/nfq3d-venv`), Cycles on the CPU, 16 spp + OpenImageDenoise (~27 s per 1080x1920 frame, 7 s per 50% still).
  Eevee only crawls on llvmpipe here. Remotion keeps the timeline, Arabic text, captions, data and sound.
- A 3D shot = `three-d/scenes/<shot>.py` (`build(scene, ctx)`) built from the library `three-d/nfq3d/` (materials, haze,
  sun/sky, camera orbit, canal, container ship...). Grow the library; never rebuild what exists. Project scene:
  `"plate3d": {"script": "<shot>"}` and a visual that draws `<Plate src={p.plate} />` plus overlays (`scenes/Plate3D.tsx`).
- Order: voice first (cue frames drive the shot) -> `three-d/render.py <slug> <scene> --still ...` (check look, framing,
  text backdrops) -> the plate (cached by key, resumes) -> `ahaf.py prep/render/...` as usual.
- Real dimensions in metres from sources; anything not checked against a picture goes to `docs/visual-references.md`
  and is never presented as a match. Procedural materials only (Poly Haven, AmbientCG, Mixamo, OSM are unreachable from
  this environment); no logos on containers or hulls.
- Maps: place names in Arabic (hybrid directive; the 3D directive's English map labels are withdrawn). Foreign names
  spoken in their own language where possible, else English.

## Founder's standing standards (2026-12-16, after EP.002 v2): they win over everything below
Full text, verbatim, and how each item is applied: `docs/standards.md`. Apply them to every video without being asked.
- **Outro `closing-short`, at most 5 s with the pause before it.** The story ends on its own last beat (usually the
  video's question, its own scene, no subtitles), then `"hold": 0.6, "fade_out": 0.5` + `nfq_breath` (`end0.4`): a
  0.4-0.7 s pause, picture and sound fading. Then: point of light → official identity image (unmodified) in a bronze
  ring → «للقصّةِ عُمقٌ آخر.» → the follow mark (small ⊕ ring, «تابع نَفَق», `@nfqdoc` under it, one light pulse +
  `nfq_tap_d5`). Narration `BRAND.endPhraseNarration ⏸ BRAND.endFollowNarration`, `"lead": 0.35, "hold": 0.6,
  "fade_out": 0.45, "captions": false`. Copy `projects/dammam-7` s11 + s12. `prep`/`qc` check pause and length.
  No hand, no button shape, no bell, no red. ~~The slogan is in NO outro~~: superseded 2026-12-21, the slogan is back in
  the outro, after the question and before the follow request (`closing-question`, hybrid section above).
  The 6 s official outro video does not fit the limit: not used in Shorts, never trimmed or edited.
- **Exception, founder 2026-12-22 («GPS اكتبيها كذا»):** GPS is WRITTEN in Latin letters (subtitles, screen,
  caption; «الـGPS» with the article) though spoken «جي بي إس». Lexicon `latin_ok` lists such acronyms; prep does not warn.
- **Names: spoken in English, written in Arabic. Never Latin in subtitles, screen text or caption** (founder, four
  times; since 2026-12-18 the English follows in parentheses at the first appearance only, `docs/hybrid-style.md`). A foreign person, company or place, the first time: `NamePlate` (Arabic big, original English small
  under it, optional role): the only Latin a viewer sees. Arabic names in Arabic only. Foreign names spoken in English
  (lexicon respelling when the voice drops a syllable), verified with `voice.py check` before delivery. Terms with an accepted Arabic word are
  translated.
- **Editorial:** NFQ looks behind the known story: find the overlooked people and decisions; credit every contributor
  by their documented role (table «من شارك في الحدث؟» in `dossier.md`); never reduce a collective achievement to one
  person; official and original sources first; recheck every number, name and date before delivery.
- **QC before every delivery:** the list in `docs/checklist.md` (hook, unexpected knowledge, accuracy and fairness,
  narration and motion, translation and pronunciation, pace, identity, clear story/outro split, outro length).

## Founder's fixed prompt (2026-12-16): the standing brief for every video
Full text, verbatim, with the founder's last amendment: `docs/malath-prompt.md`. Where it differs from
`docs/standards.md` (the outro), the standards win.
Each new video arrives with a five-line brief (topic, angle, facts or sources, audience, exception): save it as
`projects/<slug>/brief.md`. Do not rewrite these rules back to the founder.
- **Length:** target 50 s, 45–60 s including the outro (hybrid directive, was 40–60), never over 60. Narration at most 130 words; with Audar's calm
  pace (about 1.6 words/s with pauses) that means about 80 story words + the short outro (5 words, about 4 s).
  Too much? Narrow to one angle; never speed up, never cram.
- **Structure:** 0–3 s hook (shocking number, paradox or question; no definition, no history preamble) · 3–12 s the
  scene or decision it started from · 12–30 s how it happened, three facts at most · 30–45 s the effect we still live
  with today · then the video's closing question, the 0.4–0.7 s pause and the short outro (≤ 5 s together, see the
  standards above). One central idea; every sentence serves it; NFQ's angle (the small decision
  or forgotten thing that changed everything) early; link the past to today.
- **SUPERSEDED by the short outro (standards above); EP.002 v1-v2 only. Merged outro (visual `closing-follow`):** one sequence, no gap: the video's own closing question, then the FULL
  official slogan («لكلِّ قصةٍ رواية، وهنا ستجدُ رواياتٍ شكّلتْ عالمَنا الحالي.», founder 2026-12-16 after EP.002 v1
  used only its first half; same approved takes as EP.001), then ONE request, usually follow. Narration `<question>؟ ⏸⏸ BRAND.endSloganNarration ⏸ BRAND.endFollowNarration`
  (prep checks it), question text in `onscreen[0]` (`\n` between its two lines), no subtitles. Founder's example:
  «فهل كانت البئر السابعة حظًا أم إصرارًا؟ لكل قصةٍ رواية، تابع نَفَقْ.» Never stack like, comment, share and subscribe.
  Copy the scene from `projects/dammam-7` s09 (sfx included). `closing`, `cta-engage` and `outro` stay for EP.001.
- **Accuracy:** every number, date and name from at least two reliable sources (claim matrix in `dossier.md`). If
  sources differ, say so and do not settle it yourself. Estimates are called estimates. Common myths only as «رواية
  متداولة», or left out.
- **Picture:** scenes of 3–6 s (a longer narration scene changes shot inside), motion in every scene (push-in, map
  route, counter, size comparison, time shift). Screen text = titles and key numbers only; never the same number or
  fact in narration and on screen together, unless it is the hook. Subtitles stay separate from titles.
- **Outputs every time:** 1 title (short, a paradox or number, no false hype; the Short's title also goes in the
  caption block as `short_title`, at most 45 characters, Arabic only, and `caption` puts it at the top of
  `publish/caption.md` ready to copy, founder 2026-12-21; required from EP.003) · 2 narration with each segment's timing
  and word count (`script.md`) · 3 storyboard scene by scene: timing, picture, screen text, camera/animation
  (`storyboard.md`) · 4 post caption, two lines at most, ending on a discussion question · 5 pinned comment with the
  sources · 6 explicit flags of uncertain or disputed facts. 4–6: `caption` block `lines`, `sources`, `flags`,
  `pinned_flags`, `hashtags` → `publish/caption.md` (the hashtags sit inside the caption block, after a blank line,
  so the founder copies caption + hashtags in one piece; founder, 2026-12-16). Before delivering: understood in one viewing? stops the scroll
  in 3 s? leaves the viewer knowing something new? If not, rewrite shorter.

## Founder rules (2026-12-15)
- After every video, its sources (founder, 2026-12-15), now in the fixed prompt's form: `caption` block `lines` (≤ 2,
  the last a question), `sources` `[{id, name, short, url}]`, `flags`, `pinned_flags`, `hashtags`. `ahaf.py all` (or
  `caption`) writes `publish/caption.md`: the post caption, the pinned comment (YouTube with links, Instagram without,
  TikTok ≤ 150 chars with short names) and the accuracy flags. It refuses a scene source left uncited, a source missing
  from `research/sources.md`, more than two lines or no closing question. Send it with the video. (EP.001's long
  `body` caption keeps the old layout.)
- From the next episode (founder, 2026-12-16): never write «رسم توضيحي», «إعادة بناء توضيحية» or similar labels, on
  screen or in the caption `note`. The non-photographic drawn style already tells viewers it is not footage, so
  never use photoreal imagery that could pass as real footage. Keep «تقريبي» only on maps and estimated numbers.
- Every word on screen must be easy to read: no text over other text, no text over busy drawing (move it to clear
  space), never under the captions band (y ≥ 1265) or outside the safe area. Check on the stills sheet.
- **SUPERSEDED 2026-12-18 by the approved type (hybrid section above); projects made before it only.** Text style (founder, 2026-12-16; `docs/brand.md` §الخط والنصوص): one Arabic font, Almarai (bold, wide, soft), for
  subtitles, titles, labels and outro. NO black shadows on letters. **SUPERSEDED 2026-12-18 (hybrid directive): text now
  sits in the dark band `BAND`; the rest of this item is for projects made before it:** text sits on the
  picture and takes the ink of its backdrop (light on dark ground/sea/night; `C.umber` / deep bronze on bright sky,
  sand, map land). Subtitles: `caption_tone` per scene (or per line) and `caption_y` (≤ 1380) where the band crosses a
  drawing. `NamePlate tone="dark"` over sky. Measure the backdrop under each text on the stills before the render.
  **NEXT video (founder, 2026-12-16, «الفيديو الجاي… مو الحين»; not EP.002):** try a Naskh font instead of Almarai,
  with a small thin black edge (outline) around the letters. An outline is not the banned shadow or box. Test it on
  the stills (Arabic joins must show no stroke seams), then show the founder before the full render.
- Hashtags: exactly 5 per video (founder, 2026-12-16): the channel tag `#نفق` + the most specific + broader topic
  tags; `caption` refuses any other count and adds nothing on its own.
- Narration: calm, confident, mature documentary Fusha (rebrand, 2026-12-15; it replaced the earlier dialect
  permission). No shouting, no horror delivery. Unhurried, reasoning delivery (founder): `tempo` 1.0 (never above
  1.06), pauses ⏸ 0.28 / ⏸⏸ 0.6. To fit the length, cut words, never speed up (word budget: §Founder's fixed prompt). The voice is narrator_m1 as generated, with no processing:
  the founder heard the PSOLA-deepened version (`voice.timbre`, v5) as robotic and asked for the previous voice back
  (2026-12-16). Do not set `voice.timbre`; a deeper voice must come from the voice itself, never from processing.
  `voice.py check <slug>` reads the final scene audio back, phrase by phrase. **Founder 2026-12-21: «تدققين على النطق
  وتصحيحه ونبرة الصوت نفسها ولكن بشكل وثائقي أهدأ».** Every new video: `"voice": {"takes": 4, "tempo": 1.02,
  "pause": {"⏸": 0.28, "⏸⏸": 0.6}, "strict": true, "tanween": true}` (`docs/voice.md`; founder 2026-12-22: «غدًا ليس غدا،
  التنوين مهم جدًا»: every written tanween is spoken, at a pause too): the voice exactly as in EP.003 v1 (founder
  2026-12-21: «الصوت خليه زي ماهو في الأول»; the calmer-pitch trial, `calm` + `sampling`, is withdrawn), and the strict
  ear stays («تدقيق النطق يبقى»): it catches letter slips the main Whisper hides (ظ→ز, ص→س, ق→ء, ج→ش); `build` and
  `check` print each left as PRON, and none is delivered unfixed (lexicon spelling, else a synonym). Ta marbuta written with sukun (ةْ) is
  sakin: no audible h, no t (founder, 2026-12-16); `voice.py` handles the spelling and keeps the take with a
  breath-free ending. Link beats as reasoning (فَـ، لكِنَّ، فَكَيْفَ؟، إِذَنْ).
  Keep testing cheap ElevenLabs alternatives; buy nothing unapproved.
- Non-Arabic names of people and places are SPOKEN in English and WRITTEN in Arabic (founder, said four times;
  last 2026-12-16). Latin letters exist only in the narration text, so Audar says the name in English. Everything the
  viewer reads is Arabic: subtitles (`prep` rewrites each cue with lexicon `subtitle` and warns on any Latin left),
  on-screen text and the post caption. The one Latin line allowed is the small original under the Arabic name in a
  `NamePlate` at first presentation (standards §3). Add each name to the lexicon: `subtitle` (full and short forms),
  `screen_ar`, `asr_alias`.
- Length: §Founder's fixed prompt (45–60 s; EP.001 keeps its 30–115 s exception in its `project.json` "qc"). The
  story's last scene gets
  `"hold": 0.6, "fade_out": 0.5` and sfx `{"name": "nfq_breath", "cue": <last>, "off": "end0.4", "db": -24}`: a held
  pause of 0.4-0.7 s (founder standards), a dip to black under a soft breath, so the outro is never glued to the story.
- EP.001 only (superseded by the merged outro above): ONE closing, never two (founder, 2026-12-16): the last scene is `visual: closing`, `narration` =
  `BRAND.sloganNarration` + ` ⏸⏸ ` + `BRAND.cta.narration` (prep warns if it differs), `"lead": 0.5, "hold": 1.2,
  "fade_out": 0.6`. The official outro plays unaltered with the slogan; on the reveal the official identity image
  (unmodified) takes the emblem's exact place and settles as the channel badge; then the question and the
  interactive request around it (comment lights up, like changes colour, subscribe turns into a ringing bell,
  follow pill with the handle `BRAND.handle` turns to «تمّت المتابعة»). Subtitles cover the request only. Sound:
  the light closing set (`docs/sound.md`), copy the sfx block of `projects/ever-given` s07. `cta-engage` and
  `outro` stay for old projects only. «بطريقة نَفَقْ» only where it fits; «بطريقة AHAF» is retired.
- Accounts: `@nfqdoc` on every platform (`BRAND.handle`): under the outro's follow mark and in `publish/caption.md`.
- Thumbnails: one visual idea, one focal point, small emblem badge; never cram every identity symbol.

## Checks before delivery
`ahaf.py qc` must PASS (1080x1920, 30 fps, H.264/AAC, 45–60 s or the project's recorded "qc" exception, −14 LUFS, TP ≤ −1 dBTP, no black gaps or
long silences; designed fades, `fade_out` and the closing, are exempt; with `closing-short`: story-end pause 0.4–0.7 s
and pause + outro ≤ 5 s). Then the founder's quality list in `docs/checklist.md`, answered in the production report. Every number on screen must be in the
project's claim–evidence matrix.
