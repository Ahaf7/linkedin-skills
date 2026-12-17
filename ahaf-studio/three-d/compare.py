"""Side-by-side review video: the current 2D scene next to the 3D test shot, same narration.

    python3 three-d/compare.py <2d.mp4> <3d.mp4> <out.mp4> [--seconds 8.74]

Right panel (read first in Arabic): the current 2D version; left panel: the 3D test. Sound from the 3D file
(both use the same approved voice takes). Labels are drawn with Pillow + raqm in Almarai, so Arabic joins correctly.
A review file for the founder, never a published video.
"""
import argparse
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT = ROOT / "engine" / "public" / "fonts" / "Almarai-Bold.ttf"
W, H, PW, PH, TOP = 1080, 1920, 536, 953, 380
INK, PAPER, BRONZE = (17, 14, 11), (236, 226, 208), (196, 150, 92)


def labels(path, notes=()):
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)

    def text(x, y, s, size, fill, anchor="mm"):
        d.text((x, y), s, font=ImageFont.truetype(str(FONT), size), fill=fill, anchor=anchor,
               direction="rtl", language="ar")

    text(W / 2, 170, "مقارنة اللقطة نفسها", 58, PAPER)
    text(W / 2, 244, "الصوت والنص كما في الحلقة الأولى", 34, BRONZE)
    text(W * 0.75, TOP - 44, "الحالية: ثنائية الأبعاد", 34, PAPER)
    text(W * 0.25, TOP - 44, "التجريبية: ثلاثية الأبعاد", 34, PAPER)
    for i, n in enumerate(notes):
        text(W / 2, TOP + PH + 80 + i * 56, n, 32, PAPER)
    text(W / 2, H - 120, "ملف مراجعة داخلي، ليس للنشر", 30, BRONZE)
    im.save(path)


def main():
    a = argparse.ArgumentParser()
    a.add_argument("two_d"), a.add_argument("three_d"), a.add_argument("out")
    a.add_argument("--seconds", type=float, default=None)
    a.add_argument("--note", action="append", default=[], help="a line under the panels (repeatable)")
    o = a.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        bg = Path(tmp) / "bg.png"
        labels(bg, o.note)
        t = ["-t", f"{o.seconds}"] if o.seconds else []
        fc = (f"[1:v]scale={PW}:{PH}:flags=lanczos,setsar=1[r];[2:v]scale={PW}:{PH}:flags=lanczos,setsar=1[l];"
              f"[0:v][l]overlay=x={(W // 2 - PW) // 2}:y={TOP}:shortest=1[a];"
              f"[a][r]overlay=x={W // 2 + (W // 2 - PW) // 2}:y={TOP}:shortest=1,"
              "format=yuv420p[v]")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", str(bg),
                        *t, "-i", o.two_d, *t, "-i", o.three_d, "-filter_complex", fc, "-map", "[v]", "-map", "2:a?",
                        "-shortest", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-r", "30",
                        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", o.out], check=True)
    print(f"compare: {o.out}")


if __name__ == "__main__":
    main()
