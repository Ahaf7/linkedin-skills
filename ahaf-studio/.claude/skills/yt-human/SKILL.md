---
name: yt-human
description: >-
  The humanizer. Takes the AI tells out of a YouTube script, description,
  title or reply: em dashes, stock AI words, filler and the hidden
  characters AI text carries, then scores it. Use for "humanize this",
  "this sounds like AI", "make it sound like me", and before any draft from
  another yt- skill goes out.
---

# Humanize

> **NFQ (founder 2026-12-23: «وراجعيني في بقية المواضيع»):** ask the founder before using this skill in this
> project. His goal for the yt-* skills is scripts and titles.

```bash
python3 ahaf-studio/.claude/skills/yt-human/humanizer.py clean draft.txt -o clean.txt
python3 ahaf-studio/.claude/skills/yt-human/humanizer.py score draft.txt clean.txt
```

(Plugin or project install: `find ~/.claude . -path '*yt-human/humanizer.py' 2>/dev/null | head -1`.)

Then read it once more as the user would say it out loud, against
`ahaf-studio/youtube/voice.md`, and fix what still sounds written. The word
lists are in `words.json`: edit them.
