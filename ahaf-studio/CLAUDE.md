# AHAF Studio: playbook for Claude sessions

Production system for the Arabic documentary channel «AHAF Documentary». Reply to the user in Arabic and
keep reports short. Brand: `docs/brand.md` (v1 from the logo, draft until approved). Voice: `docs/voice.md`. Do not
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
- Logo: `engine/public/brand/ahaf-logo.png` is git-ignored (public repo). Without it the outro and cover fall
  back to the Cinzel wordmark; prep prints a warning.
- Any engine edit changes the engine hash and re-renders every scene (~5 min at 1080p): batch engine fixes.

## Style: High-Fidelity Stylized 2D (`docs/brand.md`)
- People use `Figure` (real proportions, clothing, 3/4 face); never stick figures or generic symbols.
- A real person, building, product or vehicle: find a visual reference first, extract its traits, redraw them
  in AHAF style (no tracing, no logos, no copying). Record reference, license and what was taken in
  `docs/visual-references.md`; if no reference was reachable, say so there and do not claim a likeness.
- Before any full render, review the model sheet (Still `Sheet`) and one tiled sheet of key frames.

## Checks before delivery
`ahaf.py qc` must PASS (1080x1920, 30 fps, H.264/AAC, 45–75 s, −14 LUFS, TP ≤ −1 dBTP, no black gaps or
long silences). Every number on screen must be in the project's claim–evidence matrix.
