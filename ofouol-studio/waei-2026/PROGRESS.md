# PROGRESS.md: «وعي» five films (PROMPT.md is the only reference)

Read this first when resuming. Then check `films/film-N/out/` and `deliverables/` before re-rendering.

## Decisions (with reasons)
- **Engine:** the existing Python compositor (`tools/cine.py`) plus `tools/mg.py` (Skia vectors, HarfBuzz Arabic via Pillow raqm, captions, watermark, sources card, end card, mix, delivery). PROMPT allows a free non-Remotion path; this one already worked and avoids downloading a headless Chrome. 1920×1080, 30 fps, H.264 + AAC.
- **Voice (current, 2026-12-09): the trainee's own recorded voice** in all six films (`tools/vo_human.py`, section «Human narration: the trainee's own voice» below). The Audar narration described next is archived, not deleted.
- **Voice (decision 2026-12-09, now archived): Audar-TTS-V1-Flash**, open weights run in this container (`tools/vo_audar.py`). No Gemini key was added and the user said to proceed with whatever we judge best ("سويه باللي تشوفينه انسب"). Why: Arabic-first expressive model; AudarAI Open License v1.0 allows commercial and non-commercial use of outputs, no attribution, no ownership claim (§2.3, 2.6, 4.4). Voices: the publisher's three synthetic male profiles ("resemble no real individual; free to use"), each turned into a calm narrator reference by reading a neutral sentence (`scripts/voices/audar.json`). Codec: NeuCodec (Apache-2.0); the official repo is login-gated, so a public copy byte-identical to it (official SHA-256 checked) is used. Runtime in a separate venv (`tools/requirements-audar.txt`); the system Python is untouched. Rejected: Voxtral TTS (CC BY-NC), Audar Turbo (narrower Community licence), Magpie (audiobook voices, NeMo), Chatterbox (not Arabic-specialised). Details in `deliverables/مقارنة مواقع الأصوات وتراخيصها.md` (section «القرار النهائي»).
- **Voice (replacement requested 2026-12-08, Gemini route, not used):** the user asked to replace the Piper voice with a natural, human-sounding Arabic narrator from one of six named sites, free and licensed. Terms checked on the official pages (`deliverables/مقارنة مواقع الأصوات وتراخيصها.md`): only **Google AI Studio / Gemini 3.8 Flash TTS** fits (free tier «Free of charge», Google claims no ownership of output, Saudi Arabia available, style prompts + pause tags + Voice design). ElevenLabs free needs «elevenlabs.io» in the published title and is non-commercial; Speechma bans automated use outside its paid API; Narakeet, Samar and Fliki free tiers are personal/non-commercial (Fliki adds a watermark). Tooling: `tools/vo_gemini.py` (voices, design, audition, choose, build) and `tools/revoice_all.py` (everything after the key, resumable). Direction per line: `scripts/voice_direction.json`. **Blocked on one user action: a free Gemini API key added to the cloud environment** (never in chat or in the repo; the repo is public).
- **Voice (previous, being replaced):** free local synthetic voice, Piper (`piper-tts`, GPL-3.0 software) with the published stock voice `ar_JO-kareem-medium` (rhasspy/piper-voices, MIT repository; male; median pitch ≈107 Hz, lowered 1 semitone with formants preserved). No cloning, no paid service, no account. The dataset licence link in the model card (github.com/AliMokhammad/arabicttstrain) no longer resolves: noted in the sources files as needing confirmation.
- **Pacing:** ≈1.9 words/s with pauses: ⏸ 0.32 s, ⏸⏸ 0.95 s, plus the pausal form (waqf) before every pause.
- **Pronunciation check:** each line is transcribed back with Whisper medium (`tools/vo.py film-N --check` → `timelines/film-N.asr.json`). A machine check only: a human listen is still needed.
- **On-screen text:** no harakat; only shadda and tanween fath are kept (PROMPT 5.2). No film titles anywhere, no personal names.
- **Old real-footage cuts:** `films/01-laqta` … `05-qatra` and the Mixkit tools are from the earlier brief. They are kept, untouched and unused: PROMPT forbids stock footage and nothing is deleted without permission.

## Facts verified (official sources, accessed 2026-12-08)
| Claim | Source |
|---|---|
| 990: security reports centre, Presidency of State Security | spa.gov.sa/w1236183, spa.gov.sa/N2236229 |
| «كلنا أمن»: security and criminal reports (extortion, fraud, account hacking, cybercrime) | my.gov.sa service 10262 (Public Security) |
| 1955: addiction counselling, free and confidential, National Committee for Narcotics Control | spa.gov.sa/1702626, spa.gov.sa/w327270 |
| 330330: forward fraudulent SMS (CST) | cst.gov.sa/en/services/Spam-Reports and CST news |
| 980: free number for reporting corruption (Nazaha) | moj.gov.sa/ar/Ministry/Pages/Nazaha.aspx, mof.gov.sa/Pages/nazaha.aspx |
The 2023 bribery statistic (58%) is not used: only a newspaper source was found.

## Script changes for the official targets (scripts/vo_v3.json)
- Film 1: added moderation, tolerance and belonging (l7); merged the advice line (l8).
- Film 2: «فالتعاطي» named explicitly; a health item (body and mind); treatment is available and confidential, for the user or someone they love (l8).
- Film 3: respect for regulations (l6); rejecting incitement (l7).
- Film 4: privacy of photos and data (l8); extortion: do not pay, report at once (l9); merged l3 and l4.
- Film 5: transparency, rejecting bribery, reporting through official channels, public money (l9).
Pending: the trainee's review of the texts (PROMPT 1.6). A changed line re-synthesises alone.

## Commands
```bash
cd ofouol-studio/waei-2026
python3 tools/vo.py film-N --check               # voice (cached per line) + timeline + ASR check
python3 films/film-N/edit.py --half --stills 3,10,20   # contact sheet → films/film-N/out/*_stills.jpg
python3 films/film-N/edit.py --jobs 3             # full render: picture, mix (-14 LUFS), mux, SRT
python3 films/film-N/edit.py --cover 41.5         # cover frame (no watermark, no captions)
python3 tools/deliver.py film-N                   # deliverables/film-N/ + verification report
```

## Status
| Film | Voice | Scenes | Render (2026-12-09 late night: the recording as read, more effects, words kept clear) | Deliverables |
|---|---|---|---|---|
| 5 الحلقة الأضعف (pilot) | trainee (recorded) | done | 84.73 s, -14.1 LUFS, TP -2.2, ASR medium 0.85 / large-v3 0.96 | done (PASS) |
| 1 قطرة حبر (ink on white) | trainee (recorded) | done | 89.80 s, -14.0 LUFS, TP -2.0, ASR medium 0.75 / large-v3 0.90 | done (PASS) |
| 2 الفاتورة (thermal receipt) | trainee (recorded) | done | 82.59 s, -13.7 LUFS, TP -2.2, ASR medium 0.87 / large-v3 0.98 | done (PASS) |
| 3 أعيد توجيهها (night network) | trainee (recorded) | done | 70.60 s, -13.5 LUFS, TP -2.1, ASR medium 0.87 / large-v3 0.92 | done (PASS) |
| 4 الباب الذي في جيبك (door, from the vertical original) | trainee (recorded) | done | 78.53 s, -13.8 LUFS, TP -2.1, ASR medium 0.91 / large-v3 0.95 | done (PASS) |
| 6 الخيط (Sadu thread, pure motion graphics) | trainee (recorded) | done | 76.80 s, -13.9 LUFS, TP -2.0, ASR medium 0.83 / large-v3 0.91 | done (PASS) |

Comparative evaluation: `deliverables/تقرير التقييم المقارن.md` (recommends film 3).
Large files are git-ignored (`.gitignore`): rebuild with the commands above.

Film 4: at first no earlier project or recording existed here, so a noir version was rebuilt from the script (now
`films/film-4/edit_noir.py`, its last render in `films/film-4/out/noir/`, both kept). On 2026-12-09 the user sent the earlier
vertical film (1080×1920, 78 s, with the original narration). It is archived in `reference/film-4/` (git-ignored: a person's
voice, public repo; the container is the only copy, so the user keeps their own). `films/film-4/edit.py` now recomposes its
scenes for 1920×1080 in code (no stretch, crop or side bars): phone on a wooden table → the door in the screen → message with
countdown → eye with a clock → red button as handle, door opens by itself → finger, time slows, «تمهّل», gold line → a teal
bolt and icon per safe habit → knock → back out to the phone → gold key. Same Audar narration; no title, no «عزيزي المتدرب»;
the earlier end card (with the title) is replaced by the unified sources and end cards.

## Voice pronunciation fixes (tools/vo.py v6, all films regenerated)
- espeak-ng drops a vowel written before the shadda (Unicode order puts fatha before shadda): every
  phrase is normalised to shadda-then-vowel. This alone fixed السلسلة, النزاهة, سجّل, تمهّل, قرّر…
- A bare long ي after an unvowelled consonant gets its kasra (تَوْقيع → tawqīʕ); a bare و/ي before alif
  inside a word gets a fatha (الدَّواء → ad-dawāʔ).
- Pausal form: final short vowels and tanween dropped, ة voiced as a soft h. Writing an explicit sukun
  on other final letters was tested (A/B, 7 lines × 2 takes, Whisper medium) and rejected: 5.05 vs 6.02.
- Per-line `say` respellings for the engine only (screen keeps the written form), e.g. فَالاعْتِدالُ → فَلِعْتِدالُ.
- `tools/vo_try.py` A/Bs wordings before they go into the script.
- Mean Whisper word match now 0.86–0.94 per film; the remaining low scores are short isolated phrases
  (e.g. «صديق يبتعد…») where Whisper itself is unreliable. A human listen is still required.

## Voice replacement and script polish (2026-12-08/09)
- Scripts improved on request (`deliverables/تعديلات النصوص.md`): 11 lines in films 1–5. Same line ids, same phrase
  count per line, same beats; on-screen sentences and report numbers unchanged.
- On-screen disclosure and the delivery docs now follow the engine recorded in the timeline (`mg.disclosure`,
  `deliver.py`): with Gemini they name «جيميناي» from «جوجل» and the Gemini licence lines.
- `tools/vo_gemini.py`: one request per line (intonation kept across the line), ⏸/⏸⏸ → `<short pause>`/`<long pause>`,
  phrase times measured (Whisper word times snapped to real silences; selftest on 26 known lines: worst edge 0.055 s),
  fits each film under 89.8 s (shrinks gaps, then at most 6 % tempo), same timeline schema as `tools/vo.py`.
- Dry run (2026-12-09) on a scratch copy of film 5, with the old line audio standing in for Gemini: build → render →
  cover → deliver → light copy all ran; `deliver.py` PASS · 87.92 s · −14.0 LUFS · TP −2.1; the contact sheet shows
  the new texts and the Gemini disclosure on the sources card. It found one bug, fixed: the build wrote line audio
  where the mixer does not read it (now `vo.LINES`). Smoke test passes. The real Gemini voice is untested (no key).
- Finish, once the key is in the environment (new session):
  `cd ofouol-studio/waei-2026 && python3 tools/revoice_all.py` → then look at each `deliverables/film-N/المشروع/contact_final.jpg`,
  update this file, commit, send the light copies. The previous timelines are kept in `timelines/_previous/`.

## Next step
Done (2026-12-09): the five films were re-voiced with Audar (two takes per phrase, best by Whisper match), rendered, delivered (all PASS)
and sent as light copies. Earlier timelines are in `timelines/_previous/`. `deliverables/film-N/film-N-light.mp4` are lighter copies
(≈6 Mb/s) for download only; the submitted file is `film-N.mp4`.

(Superseded on 2026-12-09 evening: the films now use the trainee's own voice; the human steps for it are in «Human narration:
the trainee's own voice» below. The list that follows is about the archived Audar narration.)
Human steps left: watch and listen to every film (nobody has listened to the Audar voice yet), and review the texts. Lines the
machine check flagged (Whisper can also be the one at fault):
- film 1 l7 (0.78): «التسامح» heard «التسامف», «عدوًّا» heard «عدوة».
- film 2 l5 (0.86): «سطر» heard «صطر»; l8 (0.71): «فاطلب» heard «فاطل», «ضاق بك» heard «ضاقبك».
- film 3 l7 (0.92), l8 (0.90): spelling differences only («صدى»/«صدًا», shadda).
- film 4 l8 (0.95): «لا تعطِ» heard «لا تعطي» (a long final vowel would be a grammar slip); l11: «وعيك» heard with a doubled ي.
- film 5 l2 (0.93): «الصيدلية» heard «الصيدالية»; l9 (0.95): «شفافًا» heard «شفافة».
To retake: `AUDAR_TAKES=4 <venv>/bin/python tools/vo_audar.py build film-N --check` (the take count is in the line cache key, so
every line gets more candidates; existing takes are reused), then `python3 films/film-N/edit.py --jobs 3` and `python3 tools/deliver.py film-N`.
The venv: `python3 -m venv <dir> && <dir>/bin/pip install -r tools/requirements-audar.txt` (`setup` fetches the model and codec).

## Film 6 «الخيط» (rebuilt 2026-12-09; internal name, never on screen)
- Request (2026-12-09): «غيري النص خلاص وعيدي تصميم الفيديو بطريقتك من جديد بموشن جرافيك مع مؤثرات صوتية مناسبة وراعي
  سلامة النطق بشكل مثالي وصحيح بدون موسيقى». Track 1 (intellectual security). Idea, symbolism and final script:
  `films/film-6/فكرة الفيلم.md`.
- Pure motion graphics (Skia, `films/film-6/edit.py`): a Sadu-pattern cloth whose rows are named (family, homeland, faith,
  friends); four silent hook messages pull the threads out; the last thread becomes a figure on a puppeteer's cross bar
  («في يد غيرك»); a gold knot ties it to the loom beam and the strings are cut; the shuttle re-weaves the rows, with the
  reporting pill (كلنا أمن · 990); one colour looks weak and loose, the colours return and a new hook fails; the cloth
  becomes the wall of a lit tent under the stars. No stock footage, no AI images: PROMPT rule 2 holds again.
- Sound: procedural effects and silence only (no music, no pitched drones): taps, notifications, hook clicks, creaking pulls,
  night wind, the cut, loom beats and shuttle passes, then fire, crickets and soft wind.
- Script: 8 lines, 87 words; tanween-fath endings at pauses and «وخذ» (both flagged before) were avoided on purpose.
  Voice Audar narrator_m2, 4 takes per phrase and up to 8 while Whisper medium is below a perfect match
  (`AUDAR_GOOD=1.0 AUDAR_MAX_TAKES=8 AUDAR_TAKES=4`; both are new env overrides in `tools/vo_audar.py`).
- Pronunciation (machine checks only; nobody has listened yet):
  - All 8 lines and 23 phrases are heard word for word by two judges:
    - Whisper medium, the build check: `timelines/film-6.asr.json`.
    - Whisper large-v3: `timelines/film-6.asr-large.json`, run on the final clean lines and on each phrase cut from them.
  - large-v3 caught two slips in l8 that medium had passed: «لا تكون» for «لا تكن», and «يحميه» for «يحمي». The second one
    appeared only in the assembled line.
  - Fix: generated 12 takes per l8 phrase, had both judges check each, and pinned takes 4 and 5 with the new per-line
    `"pick"` (`tools/vo_audar.py`: a seed per phrase, part of the line cache key only when present). The assembled line was
    then checked again by both judges.
- The previous version («ما بين صورتين», Kuleshov, real Mixkit footage + motion graphics) is archived, not deleted:
  script, timeline, edit and concept in `films/film-6/footage/` (README there), renders in `films/film-6/out/footage/`
  (git-ignored); rebuild from commit eaeef06. Its deviation from PROMPT rule 2 no longer applies to film 6.
- The `tools/cine.py` odd-size fix (yuv444p before `eq`/`hue`) made for that version stays: it is correct for any video layer.
- Nobody has watched or listened yet.

## Human narration: recording sheet (2026-12-09)
- Request: «عطيني النصوص بسجلها بصوتي» (the user will record the narration in their own voice). It came in while the
  "tones" experiment was building; that build was stopped.
- Sheet: `deliverables/نصوص التسجيل بالصوت البشري.html` (self-contained, subset Amiri embedded; generated from
  `scripts/vo_v3.json`, `scripts/voice_direction.json` and the current timelines). Per film: vowelled lines with
  `/` short and `//` long pauses, stressed words in bold, the tone of each line in Arabic, its current length, and the
  most the whole reading can take (gaps down to 0.35 s and tempo 1.06, the limits of `vo_gemini.fit`).
- Asked of the recording: one file per film, 2 s of silence between lines, a mistake = 2 s of silence then the whole line
  again (the last clean reading of each line is used), any phone format.
- Recordings received the same day and used: see the next section.

## Human narration: the trainee's own voice (2026-12-09, all six films)
- Request: «الآن أريدك أن تستخدمي الأصوات هذه مع توضيحها أكثر وجعلها أكثر صفاءً مع مؤثرات صوتية مناسبة بدون موسيقى
  واحذفي في نهاية الفيديوهات أن الأصوات من قِبَل الذكاء الاصطناعي وضعي بدالها صوت المتدرب», with six m4a phone recordings.
- Originals: `reference/voice/original/62482_17…22.m4a` (git-ignored: a person's voice, public repo; the container is the
  only copy here, the user keeps their own). Matched to films by transcription: `scripts/voice_human.json`.
- Tool: `tools/vo_human.py build film-N --check` (venv with faster-whisper; `HF_HUB_OFFLINE=1`). No speech generation,
  no voice change, no pitch change. Steps: decode → matching EQ (third-octave long-term spectrum pulled 70 % toward a clear
  speech curve, `HUMAN_EQ` to change; the phone recordings were very muffled, 1–3 kHz 40–50 dB under the 125 Hz peak) →
  Whisper medium word times aligned to the script → phrase cuts by a Viterbi search over silences (distance to Whisper's
  boundary, silence length, letters-at-the-reader's-pace prior; where the reader ran on, a join at a level dip inside the
  speech, no margins, fades or pauses) → pauses as read, capped (⏸ 0.75 s, ⏸⏸ 1.15 s, others 0.45 s) → high-pass, de-esser,
  light compressor → one gain per film. All six fit at the first cap level with tempo 1.000. (That was h5. Since h6 the
  sound has no EQ, de-esser or compressor, at the trainee's request: section «Sound update» below.)
- Version h5 (cuts are in the line cache key): h4 let a join land in the silence at the edge of a speech island, which in
  film 2 pushed the l1|l2 cut into «يقدّم» (l1 ended «…أن ما يقد», l2 began «دّم مجانًا»). h5 joins only at dips inside the
  speech; the changed cuts of all six films were checked phrase by phrase with Whisper (h4 vs h5: film 2 0.67 → 4.00,
  film 1 1.00 → 3.00, the others equal or better except film 5 l7, 1.42 → 1.32, both cuts imperfect inside one line).
- Disclosure: `mg.disclosure()` follows the engine; for a human voice the AI sentence ends with a full stop and the card
  says «التعليق الصوتي بصوت المتدرب. لا صور ولا مقاطع مولّدة، ولا موسيقى.»; the note under it says «لا أشخاص حقيقيون في
  المشاهد» (not «في الفيلم»: a real person narrates). Checked on the film 2 frame.
- SFX and scenes unchanged; no music. Covers re-picked at the same story moments under the new timing (times in each
  `edit.py` docstring; film 5: 33.6). The Audar renders are kept in `films/film-N/out/audar/`, their timelines and checks in
  `timelines/_previous/audar/`.
- Checks: `timelines/film-N.asr.json` (medium, per line) and `timelines/film-N.asr-large.json` (large-v3 on each line and
  phrase of the final narration, plus the same span of the original recording, so a low score that is also low in the
  original is the reading or the model, not the cutting). A before/after sample: `deliverables/مقارنة تنقية الصوت (قبل ثم بعد).mp3`
  (film 3 l1–l2, raw then cleaned, both at −18 LUFS; git-ignored).
- Results: all six PASS (table above). Lines large-v3 scored under 0.9 (final / original recording); where both are equal the
  difference comes from the reading or from Whisper, not from cutting or cleaning:
  film 1 l4 0.86/0.91 «بل يُعزل» heard «فليُعزل»; l6 0.88/0.88 «الدليل» heard «التليل»; l7 0.76/0.76 «ألّا» as «أن لا»,
  «عدوًّا، ووطنك» as «عدو وطنك»; l10 0.75/0.75 «عقل» heard «فعقل». film 2 l4e 0.75/0.75 «ينسى» heard «ينساه»; l6 0.86/0.80
  «ألّا» as «أن لا». film 3 l9 0.87/0.87 «ألّا» as «أن لا». film 4 l2 0.86/0.76 «برسالة» heard «فالبعسالة». film 5 l6
  0.89/1.00 «الثّمن» heard «ثمن» (the only line lower than its original: listen to it first); l8 0.89/0.81 «فاسأل» heard
  «فلسأل», «بعده» heard «بعدي». film 6 l2 0.80/0.70 «كلّك» heard «كله», «بلطف» heard «بلط».
- Nobody has listened yet. Human steps: listen to all six (the voice, the cleaning, every cut), especially the lines above;
  if the cleaning sounds too bright or too dull, rebuild with `HUMAN_EQ=0.5` (or 0.9) and re-render.

## Sound update (2026-12-09, night): the recording as read, louder and more effects
- Requests, in order: «علي أصوات المؤثرات وخليها أوضح كمان»; «التعليق الصوتي قبل أفضل» (asked which «before»: the
  trainee chose «صوتي قبل التنقية», the raw recording with only the very-low rumble removed and the level set);
  «اضيفي مؤثرات صوتية أكثر واوضح وتشد الانتباه».
- Narration, `tools/vo_human.py` h6: the sound is the recording as read. CHAIN is two 72 Hz high-passes only; no matching
  EQ, de-esser or compressor (`HUMAN_EQ` now defaults to 0). One gain per film, then the mix's −14 LUFS. The cuts, pauses
  and phrase times are still found on the EQ'd copy (`CUT_EQ` 0.7), so every phrase time is identical to h5 (checked for
  all six: max difference 0.000 s) and the pictures did not need a new render (`edit.py --remix`).
- Effects bed (`tools/mg.py`): `sfx_clarity` (rumble under 30 Hz out; the low thumps get upper harmonics so phone
  speakers carry them); `bed_level` (3:1 compressor above voice median −18 dB, one gain so the bed's loud moments sit
  −6 dB from the voice median, at most +20 dB, limiter at the voice median); `voice_ceiling` (while the voice speaks the
  bed stays at least 16 dB under it, PROMPT 6.4 asks 15–18; 15 ms look-ahead so it is down before a word starts);
  `spectral_ceiling` (and 15 dB under the voice in every third-octave band from 100 Hz to 8 kHz, from 65 ms before a
  word to 65 ms after it: the recording as read is dark, its 1–3 kHz band about 15 dB lower than an ordinary voice, so
  a printer, a hiss or a hit's tail could cover a consonant there while the total level still looked far down). Bug fixed on the way:
  the ceiling used to push the whole bed to digital silence in the pauses inside a line (the voice there is exactly 0);
  now it lets go when the voice is more than 25 dB under its median.
- New accents (`tools/sfx.py`, procedural, no tones that hold a pitch, no music): `hit`, `boom`, `rise` (1.4 s into a
  hit), `swoosh` (scene change), `swipe`, `pop` (something appears), `glitch` (a scam message, an unverified card).
  Each film got an «accents» block at the end of its sound section: hits on the key words (0.15 s before the phrase,
  in the breath), swooshes on scene changes, pops on icons and list items, one or two rise + boom at the peak.
  Two film 5 effects under speech were lowered (paper slide −26, low hit −28) after the overlap check.
- Measured on the stems (scratch tools `sfxmeas.py`, `accmeas.py`, `overlap.py`): the bed's loud moments now sit 3.5–6.3 dB
  under the voice median (before this evening: 12–25 dB); 15–23 accents per film, their median peak 7–13 dB under the
  voice median; while the voice speaks the bed is 24–31 dB under it on average, and in 10 ms windows it comes within
  6 dB of the speaking voice only in 0–4 spans of 30–80 ms per film (soft syllables next to a pre-existing effect).
- Results: all six PASS (table above). Whisper scores fell a little without the EQ, as expected (the muffled recording
  is harder for the machine; the words are the same): large-v3 means 0.90 / 0.98 / 0.92 / 0.95 / 0.96 / 0.91 for films
  1–6 (with the EQ: 0.92 / 0.97 / 0.96 / 0.98 / 0.96 / 0.96). Lines under 0.9 (final / same span of the original):
  film 1 l1 0.86/1.00 «بقطرة» heard «بقطر»; l6 0.88/0.88; l7 0.76/0.76; l10 0.75/0.75. film 2 l6 0.80/0.80 «بل ألّا»
  heard «الآن لا». film 3 l5 0.89/0.89; l8 0.80/0.80 «يريب» heard «يريد»; l9 0.87/0.87. film 4 l2 0.76/0.73; l9 0.89/0.89.
  film 5 l8 0.81/0.81. film 6 l2 0.60/0.70 «كلّك» heard «ككل», «بلطف» heard «بلط»; l3 0.88/1.00 «منك» heard «من»;
  l6 0.85/0.90. Listen first to the four lines under their original: film 1 l1, film 6 l2, l3, l6.
- Nobody has listened yet. If the voice sounds too dull after all, `HUMAN_EQ=0.5` (or 0.7) rebuilds it with the EQ
  (timing unchanged), then `edit.py --remix` and `deliver.py`. Effects too loud or too soft: `WAEI_BED_HITS_DB` (now −6).

### Words kept clear under the new effects (2026-12-09, late night)
- Check: Whisper medium on every line, voice stem alone vs the final mix (scratch `asr/maskcheck2.py`). With the first
  accent mix (bed 12 dB under the voice) film 2 fell from 0.865 to 0.613: «صديق يبتعد» was heard «صديقني أكتب».
- Cause: the recording as read is dark (long-term spectrum about 15 dB weak in 1–3 kHz against an ordinary voice), so
  the thermal printer under each bill item and the tails of hits sat in the consonant band while the total level still
  looked far down. A broadband margin of 16 dB (PROMPT 6.4: 15–18) alone took film 2 only to 0.613 → 0.765.
- Fix in `tools/mg.py`: `spectral_ceiling()` (15 dB under the voice in every third-octave band 100 Hz–8 kHz, 65 ms
  before and after each word; `WAEI_BAND_MARGIN_DB`), then `voice_ceiling()` at 16 dB; `Film.sfx()` moves a pop, hit,
  swipe, glitch or boom set from 0.12 s before to 0.05 s into a phrase into the breath 0.15 s before it (30 moves over
  the six films, 0.05–0.18 s each; listed in each timeline under `cues.accentsMoved`). Film 2's pop on «قل لا» lowered
  to −21 dB: in the pause at −18 its AAC encode overshot to −0.3 dBTP (FAIL); now −2.2.
- Final (voice alone / mix, mean over lines): film 1 0.782/0.765, film 2 0.865/0.861, film 3 0.867/0.868, film 4
  0.929/0.866, film 5 0.828/0.910, film 6 0.849/0.812. Under the words the bed is now 33–56 dB below the voice; in
  10 ms windows it never comes within 6 dB of the speaking voice (was 0–4 spans per film). The remaining differences
  were traced line by line (scratch `asr/maskwhere.py`: the bed kept only inside the words, only in the pauses, or only
  more than 60 ms from any word): with the bed inside the words alone Whisper matches the voice alone (film 1 l6, film 4
  l2/l11, film 6 l1/l5, film 2 l8); the changes come from accents in the pauses, even more than 60 ms from any word, and
  in film 4 l11 the word that changed («ووعيك») comes before the boom. Whisper medium on this recording also flips with
  white noise 25 dB under the voice, and film 5 scores higher with the effects than without. These are the
  recognizer's sensitivity, not covered words, but no person has listened yet.
- Cost: an accent that falls on a word is now quieter (film 4 median accent peak 17 dB under the voice median; the
  others 8–11 dB). Between lines nothing changed: the bed's loud moments still sit 3.5–6.3 dB under the voice median.
  Effects wanted louder on words: `WAEI_BAND_MARGIN_DB=12` (and less margin), then `edit.py --remix` and `deliver.py`.

## "tones" narration variant (paused, nothing built)
- Request (2026-12-09): «جربي الفيديوهات الستة بأصوات ثانية وبنبرة مناسبة حسب كل كلمة». Superseded by the human
  recording above before any film was built.
- Ready in code, main films unchanged: `scripts/vo_variants.json` (per film a second male Audar voice, temp 0.85,
  inline expression tags such as [whispers] [sighs] [curious], extra **stress** words), `tools/vo_audar.py build film-N
  --variant=tones` (words and pauses must equal the main script; stressed words lifted 4 dB from Whisper word times;
  outputs `timelines/film-N.tones.json`, `public/vo/*/film-N.tones.wav`), and `WAEI_VARIANT=tones` for `tools/mg.py`
  (renders into `films/film-N/out/tones/`).
- A quick test: the model does not speak the tags and they change length and pitch, but a [whispers] take stayed voiced,
  so whether it sounds like a whisper is unknown until someone listens.
