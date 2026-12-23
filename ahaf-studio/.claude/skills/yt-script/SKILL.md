---
name: yt-script
description: >-
  Writes a whole YouTube video script in the user's own voice: the opening,
  the promise, the sections with timestamps, and the payoff. Reads the
  user's retention notes first, so it never repeats a spot where viewers
  left. Use for "write my next video", "script for a video about...",
  "turn this idea into a video". It never uploads anything.
---

# Write the script

> **NFQ (founder 2026-12-23: this skill is for scripts and titles; the channel is new, quality first).** A script
> here is a 45-60 s Short, not a long video. Follow `ahaf-studio/CLAUDE.md` §Founder's fixed prompt: the brief
> (`projects/<slug>/brief.md`), research first (only sources actually read, two per number), the structure 0-3 / 3-12 /
> 12-30 / 30-45 s, at most 130 words with the outro (about 1.6 words a second, not 150 a minute), calm documentary
> Fusha as in `ahaf-studio/youtube/voice.md`, foreign names spoken in English and written in Arabic. Output: the
> narration ready for `project.json` (vowelled, ⏸ pauses) with the scene beats. In step 5 clean the Arabic with
> `humanizer-ar-msa`, then offer `/yt-title` only.

1. **Your setup.** Read `ahaf-studio/youtube/voice.md` and
   `ahaf-studio/youtube/channel.md`. If either is missing, make it now:
   - `voice.md`: ask for two or three of the user's own scripts or video
     transcripts, fill in `voice-template.md` (in this folder) from them,
     show it, and save it.
   - `channel.md`: fill in `channel-template.md` with the user (niche, who
     watches, how long the videos run, upload days) and save it.
2. **Retention notes.** Read `ahaf-studio/youtube/retention-notes.md` if it
   exists (`/yt-retention` writes it). Every note is a place viewers left
   before. Don't repeat any of them in this script, and say which ones you
   avoided.
3. **Opening.** Get three openings from `/yt-hook` and let the user pick.
4. **Script.** The opening, then what the video will give them, then the
   sections in order, each with a timestamp estimate (about 150 spoken
   words a minute), then the payoff, then one ask. Plain spoken words in the
   user's voice. Mark B-roll and on-screen text in [brackets].
5. **Clean it** with `/yt-human`, then save it as `script.md` and offer
   `/yt-title`, `/yt-thumb` and `/yt-seo` for the same video.

Never make up numbers, results or stories. Leave `[your number]` where the
user has to fill something in.
