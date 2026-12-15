"""NFQ brand kit: every derived brand file, made from the two official originals without changing their design.

  python tools/brandkit.py            build everything into engine/public/brand/ (git-ignored: the repo is public)

Inputs (copied byte-for-byte from the founder's upload; never edited, never regenerated):
  engine/public/brand/nfq-identity.png      official identity image (logo, profile picture)
  engine/public/brand/nfq-outro-v2-4k.mov   official outro, 3840x2160, 24 fps, 6.0 s, no audio track

Outputs:
  sound/                         sonic logo, outro soundtrack, stems, LICENSES.md (tools/nfqsound.py)
  outro/NFQ_outro_16x9_4K.mp4    long videos: original picture (stream copied, untouched) + new soundtrack
  outro/NFQ_outro_16x9_1080p.mp4 the same at 1080p
  outro/NFQ_outro_9x16.mp4       Shorts/Reels/TikTok, 1080x1920, full 6 s
  outro/NFQ_outro_9x16_short.mp4 Shorts end card, last 3.6 s (tunnel -> emblem)
  nfq-outro-1080p.mp4            mezzanine the engine plays inside the Short (no audio; the mixer adds it)
  profile/                       profile pictures 800 and 400 px (black safe margin so circular crops keep the rim)
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BRAND = ROOT / "engine" / "public" / "brand"
LOGO, OUTRO = BRAND / "nfq-identity.png", BRAND / "nfq-outro-v2-4k.mov"
SHA = {"nfq-identity.png": "170b8031e21503da", "nfq-outro-v2-4k.mov": "6c649ba9e2d56b8b"}   # sha256 prefixes

# 9:16 layout: the 16:9 picture is scaled to 1900 px wide and centre-cropped to 1080, so the emblem (49 % of the
# frame width once it settles, 4.3 s on) is complete at about 940 px; edges feather into black.
FG_W, FG_H, FEATHER = 1900, 1068, 70
SHORT_FROM = 2.35            # Shorts end card starts as the tunnel appears


def sha16(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16]


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def vertical_filter(fps=24):
    a = f"255*min(1\\,min(Y\\,{FG_H - 1}-Y)/{FEATHER})"
    return (f"[0:v]scale={FG_W}:{FG_H}:flags=lanczos,crop=1080:{FG_H},format=yuva444p,"
            f"geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':a='{a}'[fg];"
            f"color=black:s=1080x1920:r={fps}[bg];[bg][fg]overlay=0:{(1920 - FG_H) // 2}:shortest=1,"
            f"format=yuv420p,setsar=1[v]")


X264 = ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
        "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", "-movflags", "+faststart"]
AAC = ["-c:a", "aac", "-b:a", "320k", "-ar", "48000"]


def main():
    for name, want in SHA.items():
        got = sha16(BRAND / name)
        if got != want:
            sys.exit(f"{name}: checksum {got} != {want}. The official original changed: stop and ask the founder.")
    sys.path.insert(0, str(Path(__file__).parent))
    import nfqsound
    snd = BRAND / "sound"
    nfqsound.build(snd)
    wav = snd / "nfq_outro_soundtrack.wav"
    out = BRAND / "outro"
    out.mkdir(exist_ok=True)
    ff("-i", OUTRO, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", *AAC, "-shortest",
       "-movflags", "+faststart", out / "NFQ_outro_16x9_4K.mp4")
    ff("-i", OUTRO, "-i", wav, "-map", "0:v", "-map", "1:a", "-vf", "scale=1920:1080:flags=lanczos", *X264, *AAC,
       "-shortest", out / "NFQ_outro_16x9_1080p.mp4")
    ff("-i", OUTRO, "-i", wav, "-filter_complex", vertical_filter(), "-map", "[v]", "-map", "1:a", *X264, *AAC,
       "-shortest", out / "NFQ_outro_9x16.mp4")
    ff("-ss", SHORT_FROM, "-i", OUTRO, "-ss", SHORT_FROM, "-i", wav, "-filter_complex", vertical_filter(),
       "-map", "[v]", "-map", "1:a", "-af", "afade=t=in:d=0.12", *X264, *AAC, "-shortest",
       out / "NFQ_outro_9x16_short.mp4")
    ff("-i", OUTRO, "-an", "-vf", "scale=1920:1080:flags=lanczos", *X264[:6], "-crf", "14", *X264[6:],
       BRAND / "nfq-outro-1080p.mp4")
    prof = BRAND / "profile"
    prof.mkdir(exist_ok=True)
    for px in (800, 400):                                 # 3 % black margin, then a clean resize: design unchanged
        ff("-i", LOGO, "-vf", f"pad=iw*1.06:ih*1.06:(ow-iw)/2:(oh-ih)/2:black,scale={px}:{px}:flags=lanczos",
           prof / f"nfq-profile-{px}.png")
    for p in sorted([*out.glob("*.mp4"), BRAND / "nfq-outro-1080p.mp4", *prof.glob("*.png")]):
        print(p.relative_to(ROOT))


if __name__ == "__main__":
    main()
