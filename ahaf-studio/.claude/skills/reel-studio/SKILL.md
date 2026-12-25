---
name: reel-studio
description: Direct and review NFQ (نَفَقْ) documentary shots with the Reel Studio method, driving Blender and Remotion from one shot file. Use for a film scene plan, a 3D or 2.5D shot, text and sound on cue, or a picture review before delivery. Not for scripts or titles (use yt-script, yt-title).
---

# Reel Studio method for NFQ, with Blender and Remotion

Adapted from Reel Studio by Mohamed Abdou (github.com/mohamedabdou-ai/reel-studio, commit 5f0dce32, Apache-2.0). The files in
`upstream/` are unmodified copies with their licence and notice; this file is NFQ's own adaptation.

**What is not installed:** the Reel Studio app (its editor, render and check scripts). It runs on 64-bit Windows only and its
setup guide says to stop on Linux and not adapt it. So never call `node scripts/...` commands named in `upstream/`: use the
NFQ commands below. Its house looks (stickers, comment and follow cards, bouncy pops) are for social reels, not NFQ.

**Order of authority:** the founder's latest words, then the film's own approved decisions and memory notes, then
`docs/standards.md`, `docs/hybrid-style.md`, `docs/brand.md`, then this skill. Approved picture, voice and text are never redone
because this method would have done them differently.

## The six ideas that make it work

1. **Meaning before effect.** Every beat first says what the viewer understands after it. No answer, no effect.
2. **State, action, state.** A shot starts in one state, one dominant action changes it, it ends in a readable state.
3. **The cue is spoken.** The action lands on the word's onset in the voice timeline, never on a guessed second.
4. **One object carries the idea across cuts.** The same paper, lamp or place continues, so scenes connect without tricks.
5. **Hold.** The resolved state stays at least 0.6 s. Stillness and silence are choices, not gaps to fill.
6. **Look at the output, not the code.** Technical checks and the creative look are two separate reports. A passed check is
   never "approved": only the founder approves.

## Scene plan (before any render)

One row per beat, in the film's storyboard:

| Field | Decision |
|---|---|
| Words | the narration phrase and its start and end in the voice timeline |
| Takeaway | one sentence |
| Start, action, end | what is seen, the one change, what remains |
| Carried object | what continues from the previous beat and into the next |
| Technique | 2D, 2.5D or 3D, and why the lighter one is not enough |
| Light | the one motivated source, and what stays in the dark |
| Sound | the visible change that earns it, or silence |
| Evidence | source of each fact, or "atmosphere only" |
| Hardest moment | the frames to inspect first |

## Which tool does what

| Blender | Remotion |
|---|---|
| space, light, materials, shadow, real camera moves, contact between bodies | Arabic text, subtitles, numbers, maps, documents, dissolves, grain, timing of the edit |
| never Arabic text that must be read | never fake 3D of a real object |

2.5D: render the background once or from a few cameras in Blender, then move layers. It is the cheapest cinematic shot here.
Approved look for 3D shots: the mix of `projects/candle-mix2`, see `ahaf-studio/CLAUDE.md` (Approved look for 3D shots).

## One shot, one file, one command

`projects/<slug>/shot.json` holds the frame count and named `events`. The Blender scene reads them as `ctx["events"]`; texts and
sounds name the same events. Move an event and picture, text and sound move together. Example: `projects/link-test/shot.json`.

```bash
cd ahaf-studio; bash three-d/setup.sh; bash setup.sh       # once per container
PY=/home/user/ahaf-venv/bin/python
$PY tools/shot.py <slug> --still 6,60,130    # 1. Blender stills, look at them
$PY tools/shot.py <slug>                     # 2. picture, text, sound, file checks (in the background: it is slow)
$PY tools/shot.py <slug> --comp 20,60,110    # 3. finished frames to look at
$PY tools/shot.py <slug> --sound-only        # new sound, same picture
```

A new shot = `three-d/scenes/<name>.py` with `build(sc, ctx)`, built from `three-d/nfq3d/`, plus a `shot.json`. Episodes with a
`project.json` keep using `ahaf.py` and `three-d/render.py`. Blender runs as a Python module, headless: no window, no add-on
and no MCP server is needed. For Remotion API questions use the `remotion-best-practices` skill.

Cost, measured 2026-12-25 on 4 CPU cores: about 8 s per frame at 1286x724, 14 samples, upscaled to 1080p; 24 fps. So one second
of real 3D is about 3.5 minutes. Budget the film with that before promising 3D.

## Picture rules for a dark documentary

- One motivated source (candle, lamp, window). Shadows move with it. Keep a trace of cold fill so the dark still has shapes.
- Nothing passes through anything: separate bodies in the geometry, then check contact points on a zoomed still.
- Motion has weight: eased starts and stops, no floating, no mirrored symmetry, small flicker only on the flame.
- Camera: one slow move per shot, with a reason. Never a move and a second dominant action together.
- Leave empty, dark space for the text when framing in Blender. Do not cover the picture later with a box.

## Sound rules

- A sound needs a visible change. Not a word, not a camera drift. At most one accent in 0.4 s.
- It lands on the frame the action settles. Two different sounds for a repeated action, never the same one stamped.
- Voice always wins. No music unless the founder asks. Claude cannot hear: name the passage the founder should play.

## Review before delivery

Look at: first frame, each event at -1, 0, +4 and +12 frames, the hold, the last frame. Then answer in writing:
what changed and why, is the object continuous, does the cue land, is anything clipped or intersecting, is the Arabic joined and
readable at phone size, is every claim sourced, does each sound have a cause. Fix, re-render only what changed, look again.
Report separately: **checked by tool**, **looked at (which frames)**, **needs the founder's ear or eye**.

## Read when needed

`upstream/EDITORIAL.md` (planning beats) · `upstream/VISUAL-REVIEW.md` (review table) · `upstream/SOUND.md` (which sound, when) ·
`upstream/STYLE-LEARNING.md` (learning from a reference video) · `upstream/PRODUCTION-MANAGER.md` (roles on a large job) ·
`upstream/styles/documentary.md` (its map and archive look; NFQ colours and type win).
