# OFOUOL Studio — playbook for Claude sessions

The production system for the «أُفول | Ofouol» video account. **Read `IDENTITY.md` once per session**
(the brand rules: do not ask the user to re-explain them). Do not read the engine source to make a
video: the JSON + CLI below are the interface. Reply to the user in Arabic.

## Make a video (the cheap path)

```bash
cd ofouol-studio && bash setup.sh --all               # once per container (whisper + music removal)
#   research first (facts, story, exact texts, voices from many networks): write meta.research
python3 studio.py new <slug> --template speech-montage --theme gold --title "امتنان"
#   edit projects/<slug>/project.json  (voice clips, cues, shots, sources, meta)
python3 studio.py transcribe media/ep.mp3 --from 39:00 --to 41:00   # pick lines (cached, needs whisper)
python3 studio.py separate media/ep.mp3 --from 6:50 --to 7:30      # only if music sits under the voice
python3 studio.py fetch <slug>      # Mixkit shots + audio URLs into the shared cache
python3 studio.py check <slug>      # text, timing, safe area, B-roll registry, speakers, cut edges
python3 studio.py still <slug> --half   # 4 PNG frames: look at ONE combined image, not a video
python3 studio.py preview <slug>    # 540p + out/contact_preview_9x16.jpg (look at the sheet)
python3 studio.py render <slug>     # 1080p; only changed segments re-render
python3 studio.py qc <slug>         # must PASS before sending; read out/contact_9x16.jpg
python3 studio.py done <slug>       # after delivery: record shots/speakers as used
```

Once the JSON is right, `python3 studio.py make <slug>` does check, fetch, render, qc and subtitles in
one call and prints about 6 lines (full log in `out/make.log`, read it only if something fails).
Use `make <slug> --preview` for a quick 540p pass.

Deliver: `out/<slug>_9x16.mp4`, the text of `out/caption.txt`, and source links with times.

## Token rules (the point of this system)

- Never edit or re-render a finished video unless the user asks for that video by name.
- Prefer `make` over separate commands; read `make.log`, images or engine code only when needed.
- Keep replies to the user short: result, link or path, and what needs their decision.

- Never rewrite the pipeline for a video. Content changes = edit `project.json`; looks = a theme JSON in
  `library/themes/`; a truly new visual idea = a small design module in `ofouol/designs/` (see its
  `__init__.py`). Sounds = `library/sfx/manifest.json` (procedural generator or a file in `library/sfx/files/`).
- To fix one line or one shot, edit that entry and re-run `render`: the cache re-renders only the
  segments it touches (one caption edit took 2.6 s instead of 18 s in the demo).
- Look at images, not videos: `still` frames and the contact sheets. Combine several frames into one
  image before reading it.
- Quote timings come from `transcribe` (cached per file+range) or `align` (writes `at` into the JSON),
  so Whisper never runs twice on the same audio.
- The style is fixed since 2026-12-07 (IDENTITY.md, "الأسلوب المعتمد"): one static shot per line, hard cuts, title card at
  the END (`timeline.title_at`), no speaker tag, 35-45 s. Those are the defaults now; do not add whips or moves.
- `check` before `preview`, `preview` before `render`; never send a video whose `qc` fails.

## project.json in one screen

```jsonc
{
 "template": "speech-montage", "theme": "gold", "formats": ["9x16"],      // + "16x9", "1x1"
 "meta": {"title": "امتنان", "title_en": "Gratitude", "slug": "imtinan", "category": "happiness",
          "caption_ar": "...", "caption_en": "...", "speakers": [],
          "research": {"summary": "the story and facts, checked", "references": ["ref 1", "ref 2"]}},
 "title": {"ar": "امتنان", "en": "Gratitude", "dur": 2.4},                 // optional title card
 "voice": [{"id": "v1", "src": "media/ep215.mp3", "url": "https://...mp3", "in": "39:40.0",
            "out": "39:57.2", "speaker": "عبدالله السعدون", "lang": "ar", "gain_db": 0,
            "separate": false, "declip": false}],   // music bed under the voice / clipped source
 "cues":  [{"ar": "سطر واحد", "en": "One line", "voice": "v1", "at": ["39:40.2", "39:42.6"]}],
          // "at" = times in the SOURCE file; or "t" = output times; or nothing = spread by length
 "shots": [{"src": "mixkit:51108", "in": 2.0, "until": "cue:1", "motion": "push_in_slow",
            "transition": "whip", "sfx": ["wind_gust", {"name": "footsteps", "db": -14}],
            "zoom": 1.1, "y": -0.3, "gain": 0.85, "section": false, "grade": "warm_dark"},
           {"src": "media/upload.mov", "lipsync": true}],   // after: studio sync <slug> media/upload.mov
          // src: mixkit:ID | media/file.mp4 | image.jpg | color:#101418 | https://...
          // timing: "until": "cue:K" (ends where cue K starts) | "until": 12.5 | "dur": 3 | nothing = fill evenly
 "audio": {"ambience": ["stream"], "foley_db": -12, "lufs": -14},           // overrides of defaults.json
 "audio_extra": [{"sound": "impact_soft", "t": 12.3, "db": -10}],
 "design": [{"module": "letterbox", "z": "under", "params": {"bar": 0.06}}],
 "layout": {"9x16": {"ar_y": 0.5}},                                         // per-format layout overrides
 // since 2026-12-30: "until": "title" (last shot before the closing card) | cue "keep_tashkeel": true (Quran, poetry)
 // style.text: "color", "dark", "color_grad": [4 stops], "text_alpha" (theme "copper": give every video its own colour)
 // audio: "transition_sounds": {"default": [...], "cut": [...], "title": [...]} rotate per cut; "cut_talk_db" softens cuts under speech
 "sources": [{"program": "بودكاست فنجان", "episode": "215", "title": "...", "speaker": "...",
              "url": "https://www.youtube.com/watch?v=...", "t": ["39:38", "39:59"], "handles": ["@x"]}]
}
```

Merge order: `library/defaults.json` <- template <- project; style = `library/themes/<theme>.json` <- `"style"`.
`studio timeline <slug>` prints the resolved timeline; `studio library [kind]` lists names.

## Two helpers

- `python3 tools/sfx_prep.py <slug> projects/<slug>/sfx.json`: trims the sounds downloaded for this video
  (`projects/<slug>/media/sfx/raw/*.mp3`) and registers them in `library/sfx/manifest.local.json`. That file and the
  sounds are git-ignored: licensed effects are downloaded fresh per video and **never committed**.
- `python3 tools/contrast.py <slug> [sheet.jpg]`: the weakest letters of every caption. Fix each `LOW` shot with
  `gain`, or with a static `zoom` + `motion` x/y that moves the bright spot off the text.

## Layout of the folder

- `studio.py` CLI · `ofouol/` engine (project, textlayer, video, audio, sfxgen, render, qc, registry,
  align, sync, fetch, subtitles, server, designs/) · `library/` fonts (OFL), icons (CC0), themes,
  formats, filters, motions, transitions, sfx, templates, registry · `ui/index.html` the interface
  (`studio serve` locally; also works standalone as a JSON builder; refresh its embedded library with
  `studio ui-bundle` after changing the library) · `projects/<slug>/` content + `media/` (git-ignored) +
  `out/` (git-ignored) · `tools/` the two helpers · `tests/` synthetic demo media and smoke test.
- Caches: `.cache/` (downloads, generated sounds, transcripts) and `projects/*/.build/` (segments,
  mixes). Cache keys include a fingerprint of the engine code, so editing `video.py` re-renders video
  segments and editing `audio.py` re-mixes, automatically.

## Environment

- Use the cloud environment **"Video editing (Whisper + SFX)"**: it allows assets.mixkit.co, mixkit.co,
  huggingface.co (+ cdn hosts), the podcast hosts (Thmanyah, Acast, Anchor, RedCircle) and
  itunes.apple.com. The Default environment blocks Mixkit and Hugging Face (`fetch` will say so).
- `setup.sh` installs the Python deps; ffmpeg 6, Pillow with raqm (Arabic shaping) and numpy are in the
  base image. Optional: `pip install faster-whisper` for `transcribe`/`align`.

## Content rules `studio check` enforces (from IDENTITY.md)

Fresh B-roll (registry), varied speakers, no repeated topic, `meta.research` filled, sources not all
from Thmanyah, and in poetry every voice clip covered by a filmed (lipsync) shot of the reciter.

## Not verified here

- `separate` was checked end to end with a stand-in model (STFT/chunking reconstruct the input at
  ~59 dB, clips align). The first run with the real `Kim_Vocal_2.onnx` (Hugging Face
  `seanghay/uvr_models`, fetched once into `.cache/models/`) needs an environment that allows
  huggingface.co: listen to the result and read `residual_db` before trusting it.
- The per-video looks of «الوقت» (afterglow rose) and «الجمعة» (ivory gold) were made with the old
  scripts and are not themes yet: add them to `library/themes/` when one is reused.

## Verification after changing the engine

`bash tests/smoke.sh` (synthetic media, no network): check, still, preview, render 9x16, qc must pass.
