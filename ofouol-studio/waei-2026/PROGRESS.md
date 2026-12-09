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
| 5 الحلقة الأضعف (pilot) | done | done | 89.53 s, -14.0 LUFS, TP -2.0 | done (PASS) |
| 1 قطرة حبر (ink on white) | done | done | 89.59 s, -14.0 LUFS, TP -2.0, ASR 0.83 | done (PASS) |
| 2 الفاتورة (thermal receipt) | done | done | 83.73 s, -14.1 LUFS, TP -1.8, ASR 0.83 | done (PASS) |
| 3 أعيد توجيهها (night network) | done | done | 79.07 s, -14.0 LUFS, TP -2.1, ASR 0.92 | done (PASS) |
| 4 الباب الذي في جيبك (noir door) | done | done | 89.33 s, -14.1 LUFS, TP -2.1, ASR 0.92 | done (PASS) |

Comparative evaluation: `deliverables/تقرير التقييم المقارن.md` (recommends film 3).
Large files are git-ignored (`.gitignore`): rebuild with the commands above.

Film 4: no earlier project or recording exists in this environment (`reference/film-4`, `public/vo/film-4.m4a` not found), so it is rebuilt from the script.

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
In progress (2026-12-09): Audar audition → voice per film → build, render, cover, deliver, light copy for the five films (`AUDAR_PY=<venv>/bin/python python3 tools/revoice_all.py`).
Before the replacement, all five films were delivered. `deliverables/film-N/film-N-light.mp4` are lighter copies (≈6 Mb/s) for
download only; the submitted file is `film-N.mp4`. Then the human steps: watch and listen to every film, review the texts, confirm the voice dataset licence.
