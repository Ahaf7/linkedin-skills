#!/usr/bin/env python3
"""Mixkit helper for the «ملتقى وعي» films.

  search  TERM [TERM ...]          print id, orientation and title of results (cached HTML)
  sheet   OUT.jpg ID [ID ...]       contact sheet of thumbnails (3 frames per clip) with ids
  free    TERM [TERM ...]          like search, but only clips under the Mixkit Stock Video Free License
  info    ID [ID ...]               title, page URL, author, licence (videoFree|videoRestricted), AI markers
  get     ID [ID ...]               download the 1080p file (Free-licence items only) into the shared cache

Everything goes through curl so the session proxy applies. Pages and thumbnails
are cached under ofouol-studio/.cache/mixkit_pages and .cache/media/mixkit.
"""
import html
import json
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

STUDIO = Path(__file__).resolve().parents[2]
CACHE = STUDIO / ".cache"
PAGES = CACHE / "mixkit_pages"
MEDIA = CACHE / "media" / "mixkit"
THUMBS = CACHE / "mixkit_thumbs"
for d in (PAGES, MEDIA, THUMBS):
    d.mkdir(parents=True, exist_ok=True)


def curl(url, dest=None, timeout=60):
    cmd = ["curl", "-fsSL", "-m", str(timeout), "--retry", "5", "--retry-delay", "4", url]
    if dest:
        cmd += ["-o", str(dest)]
        return subprocess.run(cmd, stderr=subprocess.PIPE).returncode == 0
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def page(url, key):
    p = PAGES / (re.sub(r"[^a-z0-9_-]+", "_", key) + ".html")
    if p.exists() and p.stat().st_size > 2000:
        return p.read_text(encoding="utf-8", errors="replace")
    s = curl(url)
    if s:
        p.write_text(s, encoding="utf-8")
    return s


CARD = re.compile(r'data-algolia-analytics-object-id="video-(\d+)".*?<img src="([^"]+)"[^>]*alt="([^"]*)"[^>]*width="(\d+)" height="(\d+)"', re.S)


def search(term, pages=1):
    out = []
    for n in range(1, pages + 1):
        url = f"https://mixkit.co/free-stock-video/{term}/" + (f"?page={n}" if n > 1 else "")
        s = page(url, f"{term}_{n}")
        for vid, thumb, alt, w, h in CARD.findall(s):
            orient = "V" if int(h) > int(w) else "H"
            out.append((int(vid), orient, html.unescape(alt).strip().rstrip(".")))
    seen, res = set(), []
    for r in out:
        if r[0] not in seen:
            seen.add(r[0])
            res.append(r)
    return res


def thumb(vid, k):
    p = THUMBS / f"{vid}-{k}.jpg"
    if not p.exists():
        curl(f"https://assets.mixkit.co/videos/{vid}/{vid}-thumb-360-{k}.jpg", p, timeout=30)
    return p if p.exists() and p.stat().st_size > 500 else None


def sheet(out, ids, frames=(0, 1, 2), w=300):
    font = ImageFont.truetype(str(STUDIO / "library/fonts/Inter[opsz,wght].ttf"), 22)
    h = int(w * 9 / 16)
    rows = []
    for vid in ids:
        ims = []
        for k in frames:
            p = thumb(vid, k)
            im = Image.open(p).convert("RGB") if p else Image.new("RGB", (w, h), (60, 0, 0))
            im.thumbnail((w, h))
            canvas = Image.new("RGB", (w, h), (20, 20, 20))
            canvas.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
            ims.append(canvas)
        rows.append((vid, ims))
    cols = 2
    cw = w * len(frames) + 8
    W = cw * cols
    H = (h + 28) * ((len(rows) + cols - 1) // cols)
    sh = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(sh)
    for i, (vid, ims) in enumerate(rows):
        x0 = (i % cols) * cw
        y0 = (i // cols) * (h + 28)
        for j, im in enumerate(ims):
            sh.paste(im, (x0 + j * w, y0 + 28))
        d.text((x0 + 4, y0 + 2), str(vid), fill=(255, 220, 120), font=font)
    sh.save(out, quality=82)
    print(out, len(rows), "clips")


LIC = re.compile(r"(Mixkit[^<]{0,60}License)", re.I)


def item_url(vid):
    """Real item page: the slug comes from the cached search pages."""
    pat = re.compile(r'href="(/free-stock-video/[a-z0-9-]+-%d/)"' % vid)
    for p in PAGES.glob("*.html"):
        if p.name.startswith("item_"):
            continue
        m = pat.search(p.read_text(encoding="utf-8", errors="replace"))
        if m:
            return "https://mixkit.co" + m.group(1)
    return None


def info(vid):
    url = item_url(vid)
    if not url:
        return {"id": vid, "title": "", "url": "", "license": [], "ai_markers": [], "free": False, "error": "slug not found: run search first"}
    s = page(url, f"item_{vid}")
    title = re.search(r"<title>(.*?)</title>", s, re.S)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', s)
    # The download box names the licence of THIS item: videoFree (commercial or personal use,
    # 1080p offered free) or videoRestricted (free 720p for personal use only, 1080p is paid).
    lic = sorted(set(re.findall(r'data-license="(\w+)"', s)))
    author = re.search(r'created by ([^"]+?) that you can use', s)
    ai = sorted(set(m.lower() for m in re.findall(r"\b(ai[- ]generated|generative ai|made with ai)\b", s, re.I)))
    tags = re.findall(r'href="/free-stock-video/([a-z0-9-]+)/"[^>]*>\s*([^<]{2,40})\s*</a>', s)
    return {"id": vid, "title": html.unescape(title.group(1)).replace(" - Free Stock Video", "").strip() if title else "",
            "url": canon.group(1) if canon else url, "license": lic, "free": lic == ["videoFree"],
            "author": html.unescape(author.group(1)) if author else "", "ai_markers": ai,
            "file": f"https://assets.mixkit.co/videos/{vid}/{vid}-1080.mp4"}


def get(vid):
    if not info(vid)["free"]:
        print(vid, "REFUSED: not under the Mixkit Stock Video Free License")
        return None
    dest = MEDIA / f"{vid}.mp4"
    if dest.exists() and dest.stat().st_size > 10000:
        return dest
    tmp = dest.with_suffix(".part")
    ok = curl(f"https://assets.mixkit.co/videos/{vid}/{vid}-1080.mp4", tmp, timeout=300)
    if ok and tmp.exists() and tmp.stat().st_size > 10000:
        tmp.replace(dest)
        return dest
    tmp.unlink(missing_ok=True)
    return None


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "search":
        for t in args:
            res = search(t)
            print(f"## {t} ({len(res)})")
            print("  " + " | ".join(f"{v}{'v' if o == 'V' else ''} {a}" for v, o, a in res))
    elif cmd == "free":
        # search, then keep only items under the Free licence (ids >= 99800 skipped: newer uploads
        # are where AI-made clips appear, so they are left out on principle)
        for t in args:
            res = [r for r in search(t) if r[0] < 99800]
            ok = [r for r in res if info(r[0])["free"]]
            print(f"## {t} ({len(ok)}/{len(res)} free)")
            print("  " + " | ".join(f"{v}{'v' if o == 'V' else ''} {a}" for v, o, a in ok))
    elif cmd == "sheet":
        sheet(args[0], [int(a) for a in args[1:]])
    elif cmd == "info":
        for a in args:
            print(json.dumps(info(int(a)), ensure_ascii=False))
    elif cmd == "get":
        for a in args:
            p = get(int(a))
            print(a, "OK" if p else "FAILED", p or "")


if __name__ == "__main__":
    main()
