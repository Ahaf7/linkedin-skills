# PROGRESS.md: «وعي» five films (PROMPT.md is the only reference)

Read this first when resuming. Then check `films/film-N/out/` and `deliverables/` before re-rendering.

## Decisions (with reasons)
- **Engine:** the existing Python compositor (`tools/cine.py`) plus `tools/mg.py` (Skia vectors, HarfBuzz Arabic via Pillow raqm, captions, watermark, sources card, end card, mix, delivery). PROMPT allows a free non-Remotion path; this one already worked and avoids downloading a headless Chrome. 1920×1080, 30 fps, H.264 + AAC.
- **Voice (decision 2026-12-09): Audar-TTS-V1-Flash**, open weights run in this container (`tools/vo_audar.py`). No Gemini key was added and the user said to proceed with whatever we judge best ("سويه باللي تشوفينه انسب"). Why: Arabic-first expressive model; AudarAI Open License v1.0 allows commercial and non-commercial use of outputs, no attribution, no ownership claim (§2.3, 2.6, 4.4). Voices: the publisher's three synthetic male profiles ("resemble no real individual; free to use"), each turned into a calm narrator reference by reading a neutral sentence (`scripts/voices/audar.json`). Codec: NeuCodec (Apache-2.0); the official repo is login-gated, so a public copy byte-identical to it (official SHA-256 checked) is used. Runtime in a separate venv (`tools/requirements-audar.txt`); the system Python is untouched. Rejected: Voxtral TTS (CC BY-NC), Audar Turbo (narrower Community licence), Magpie (audiobook voices, NeMo), Chatterbox (not Arabic-specialised). Details in `deliverables/مقارنة مواقع الأصوات وتراخيصها.md` (section «القرار النهائي»).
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
| Film | Voice | Scenes | Render | Deliverables |
|---|---|---|---|---|
| 5 الحلقة الأضعف (pilot) | Audar m2 | done | 88.40 s, -14.1 LUFS, TP -2.1, ASR 0.98 | done (PASS) |
| 1 قطرة حبر (ink on white) | Audar m3 | done | 89.80 s, -14.1 LUFS, TP -2.2, ASR 0.98 | done (PASS) |
| 2 الفاتورة (thermal receipt) | Audar m2 | done | 82.77 s, -14.0 LUFS, TP -2.2, ASR 0.97 | done (PASS) |
| 3 أعيد توجيهها (night network) | Audar m2 | done | 76.00 s, -14.0 LUFS, TP -2.2, ASR 0.98 | done (PASS) |
| 4 الباب الذي في جيبك (door, from the vertical original) | Audar m3 | done | 81.67 s, -14.0 LUFS, TP -2.0, ASR 0.99 | done (PASS) |
| 6 ما بين صورتين (Kuleshov; real footage + motion graphics) | Audar m2 | done | 87.30 s, -14.0 LUFS, TP -2.1, ASR 0.96 | done (PASS) |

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

## Film 6 «ما بين صورتين» (requested 2026-12-09)
- Request: a new cinematic film «بطريقتك», no music, a new strong script; then: combine real footage with motion graphics and
  use the example of the first filmmakers. Track 1 (intellectual security). Idea and symbolism: `films/film-6/فكرة الفيلم.md`.
- **Deviation from PROMPT rule 2 (no stock footage), on the user's request:** 15 Mixkit clips (all `data-license="videoFree"`,
  no AI markers; Mixkit Stock Video Free License: commercial use, no attribution, must add creative value). They are listed
  with pages and uses in `scripts/vo_v3.json` (`footage`) and in `deliverables/film-6/المصادر والتراخيص.md`. The sources card
  says the people in the shots are actors from a free stock library and unrelated to the subject. If the competition requires
  pure motion graphics, this film does not qualify as it stands.
- The Kuleshov experiment (Lev Kuleshov, about 1918–1921; original footage lost, accounts differ) is run on the viewer: the
  narrator falls silent, «جرّب بنفسك» and a drawn countdown, then context shot → the same face, three times, with a question
  each. Then the same trick today (cards in a phone, a cut, «يصنع عدوًّا»), «أوقف العرض» with a freeze and silence, the whole
  scene, official sources and reporting (كلنا أمن · 990), and the vertical card widening to the full 16:9 frame.
- Script: 9 lines (`films/film-6/فكرة الفيلم.md`, «النص النهائي»). Voice Audar narrator_m2, 3 takes per phrase.
- Engine fix (`tools/cine.py` VideoLayer): with an odd window size, `eq`/`hue` grades went through 4:2:0 and dropped a column
  (405 → 404), which sheared the raw frames. Odd sizes now go through `format=yuv444p` first. Films 1–5 have no video layers,
  so they are not affected.
- Machine check flags to listen to: l4 «عدوًّا» heard «عدوة»; l5 «إنسانًا» heard «إنسانه»; l7 «وخذ» heard «واخذ»;
  l8 «رأيًا» heard «رأية» (tanween fath endings are a frequent Whisper error). Nobody has watched or listened yet.

