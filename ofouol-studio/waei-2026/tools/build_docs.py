#!/usr/bin/env python3
"""Build the written deliverables of the «ملتقى وعي 2026» films from scripts/films.json.

Outputs (all under waei-2026/):
  films/NN-slug/README.md          production package per film (concept .. scenario)
  films/NN-slug/vo_clean.txt       clean read copy, one film
  scripts/VO_clean_all.md          clean read copies of the five films
  scripts/VO_performance_all.md    performance scripts (timing, pauses, emphasis, tone)
  scripts/pdf/*.pdf                the same two documents as print-ready PDFs (needs Playwright)

Usage: python3 waei-2026/tools/build_docs.py [--no-pdf]
"""
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT.parent / "library" / "fonts"
DATA = json.loads((ROOT / "scripts" / "films.json").read_text(encoding="utf-8"))

TAIL = 6.0  # closing hold (~1.5 s) + uniform end card (~4.6 s)
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def mmss(t):
    t = int(round(t))
    return f"{t // 60}:{t % 60:02d}"


def is_silent(seg):
    return seg["marked"].startswith("(")


def clean(marked, breaks=True):
    s = marked.replace("**", "")
    if breaks:
        s = re.sub(r"\s*/{2,3}\s*", "\n", s)
    else:
        s = re.sub(r"\s*/{2,3}\s*", " ", s)
    s = re.sub(r"\s*/\s*", " ", s)
    s = re.sub(r"[ \t]+", " ", s)
    return "\n".join(line.strip() for line in s.split("\n") if line.strip())


def words(marked):
    return sum(1 for tok in clean(marked, breaks=False).split() if re.search(r"[ء-ي]", tok))


def speech_seconds(marked):
    """Rough read time: 2 words/s for slow literary delivery, plus the marked pauses."""
    if marked.startswith("("):
        return 0.0
    n = words(marked)
    p3 = marked.count("///")
    p2 = marked.count("//") - p3
    p1 = marked.count("/") - 2 * p2 - 3 * p3
    return n / 2.0 + p1 * 0.45 + p2 * 0.9 + p3 * 1.8


def film_dir(f):
    return ROOT / "films" / f"{f['n']:02d}-{f['slug']}"


def totals(f):
    speech = sum(speech_seconds(s["marked"]) for s in f["segments"])
    body = f["segments"][-1]["t"][1]
    return speech, body, body + TAIL


# ---------------------------------------------------------------- markdown

def md_marked(marked):
    s = marked.replace("///", " ⏸⏸ ").replace("//", " ‖ ").replace("/", " | ")
    return re.sub(r"\s+", " ", s).strip()


def md_performance(f):
    speech, body, total = totals(f)
    out = [f"## الفيلم {f['n']}: «{f['title']}»",
           f"**{f['track_no']}:** {f['track']} — {f['track_sub']}  ",
           f"**مدة التسجيل التقريبية:** نحو {round(speech)} ثانية من الكلام، داخل فيلم مدته نحو {round(total)} ثانية (منها {int(TAIL)} ثوانٍ للبطاقة الختامية وشاشة النهاية).",
           ""]
    for i, s in enumerate(f["segments"], 1):
        out.append(f"### المقطع {i} · ({mmss(s['t'][0])}–{mmss(s['t'][1])})")
        if is_silent(s):
            out.append(f"> {s['marked']}")
        else:
            out.append(f"> {md_marked(s['marked'])}")
            out.append("")
            out.append(f"- **النبرة:** {s['tone']}")
            out.append(f"- **السرعة:** {s['pace']} · قراءة تقديرية ≈ {speech_seconds(s['marked']):.0f} ث")
            emph = re.findall(r"\*\*(.+?)\*\*", s["marked"])
            if emph:
                out.append(f"- **التأكيد على:** {'، '.join(emph)}")
            out.append(f"- **توجيه الأداء:** {s['perf']}")
        out.append(f"- **على الشاشة:** {s['picture']}")
        out.append(f"- **الصوت:** {s['sound']}")
        out.append("")
    return "\n".join(out)


def md_clean(f):
    out = [f"## {f['n']}. {f['title']}", f"*{f['track_no']}: {f['track']}*", ""]
    for i, s in enumerate(f["segments"], 1):
        if is_silent(s):
            out.append(f"**({i})** — صمت —")
        else:
            out.append(f"**({i})** " + clean(s["marked"]).replace("\n", "  \n"))
        out.append("")
    return "\n".join(out)


def md_package(f):
    speech, body, total = totals(f)
    d = []
    d.append(f"# الفيلم {f['n']}: «{f['title']}» ({f['title_en']})")
    d.append(f"**{f['track_no']}:** {f['track']} — *{f['track_sub']}*  ")
    d.append(f"**المدة المخططة:** نحو {round(total)} ثانية · **الكلام:** نحو {round(speech)} ثانية · **المقاس:** 16:9 بدقة 1920×1080 (ونسخة 9:16 للمنصات)")
    d.append("")
    d.append(f"> {f['logline']}")
    d.append("")
    d.append("## 1. الفكرة المحورية")
    d.append(f["idea"])
    d.append("")
    d.append(f"**الافتتاحية (أول 3 ثوانٍ):** {f['hook']}  ")
    d.append(f"**السؤال أو المفارقة:** {f['question']}")
    d.append("")
    d.append("**تطور الحبكة:**")
    for i, p in enumerate(f["plot"], 1):
        d.append(f"{i}. {p}")
    d.append("")
    d.append("## 2. الرمزية والدلالات البصرية")
    d.append("| العنصر | دلالته |")
    d.append("|---|---|")
    for a, b in f["symbolism"]:
        d.append(f"| {a} | {b} |")
    d.append("")
    d.append("## 3. الهدف والرسالة التوعوية")
    d.append(f["message"])
    d.append("")
    d.append("**سلوكيات عملية يخرج بها المشاهد:**")
    for p in f["practices"]:
        d.append(f"- {p}")
    d.append("")
    d.append(f"**العبارة الختامية:** «{f['closing_line']}»  ")
    d.append(f"**سطر الختام على الشاشة:** «{f['tagline']}»  ")
    d.append(f"**البطاقة العملية:** {' / '.join(f['card'])}")
    d.append("")
    d.append("## 4. لماذا هذه الفكرة أصيلة")
    d.append(f["originality"])
    d.append("")
    d.append("## 5. الهوية البصرية والصوتية لهذا الفيلم")
    d.append(f"- **الصورة:** {f['look']}")
    d.append(f"- **الصوت (بلا موسيقى):** {f['sound']}")
    d.append("")
    d.append("## 6. نص التعليق الصوتي النظيف")
    d.append("انظر الملف `vo_clean.txt` في هذا المجلد (والنسخة المجمعة في `scripts/`).")
    d.append("")
    d.append("```text")
    d.append(vo_clean_txt(f).strip())
    d.append("```")
    d.append("")
    d.append("## 7–8. نص الأداء والسيناريو التنفيذي بالتوقيت")
    d.append("الرموز: `|` وقفة قصيرة · `‖` وقفة متوسطة · `⏸⏸` صمت درامي · **الخط العريض** كلمة تُؤكَّد.")
    d.append("")
    d.append("| الوقت | التعليق الصوتي | على الشاشة | الصوت |")
    d.append("|---|---|---|---|")
    for s in f["segments"]:
        vo = "— صمت —" if is_silent(s) else md_marked(s["marked"])
        d.append(f"| {mmss(s['t'][0])}–{mmss(s['t'][1])} | {vo} | {s['picture']} | {s['sound']} |")
    d.append(f"| {mmss(body)}–{mmss(body + 4)} | — | «{f['tagline']}» ثم البطاقة العملية: {' / '.join(f['card'])} | يبقى صوت المكان ثم يخفت |")
    d.append(f"| {mmss(body + 4)}–{mmss(total)} | — | شاشة النهاية الموحدة: الشعار الرسمي للمؤسسة، «عمل المتدرب: أحمد حسن علي الفود»، الكلية التقنية بخميس مشيط، ملتقى وعي 2026 | نفَس هواء هادئ |")
    d.append("")
    d.append("## 9. المراجع التي بُنيت عليها المعلومات")
    for r in f["refs"]:
        d.append(f"- {r}")
    d.append("")
    d.append("## 10–16. ما يُضاف بعد التنفيذ")
    d.append("لوحة المشاهد من اللقطات الفعلية، وروابط اللقطات وتراخيصها (`licenses.md`)، والنسخة الأولية بلا تعليق، والنسخة النهائية بصوتك، وملف SRT، وصورة الغلاف، وملفات المشروع القابلة للتعديل.")
    d.append("")
    return "\n".join(d)


def vo_clean_txt(f):
    out = [f"{f['title']}", f"{f['track_no']}: {f['track']}", ""]
    for i, s in enumerate(f["segments"], 1):
        out.append(f"({i})")
        out.append("— صمت —" if is_silent(s) else clean(s["marked"]))
        out.append("")
    return "\n".join(out)


# ---------------------------------------------------------------- html / pdf

CSS = """
@font-face { font-family: 'Amiri'; src: url('file://%(fonts)s/Amiri-Regular.ttf'); font-weight: 400; }
@font-face { font-family: 'Amiri'; src: url('file://%(fonts)s/Amiri-Bold.ttf'); font-weight: 700; }
@font-face { font-family: 'Tajawal'; src: url('file://%(fonts)s/Tajawal-Medium.ttf'); font-weight: 500; }
@font-face { font-family: 'Tajawal'; src: url('file://%(fonts)s/Tajawal-Bold.ttf'); font-weight: 700; }
@page { size: A4; margin: 16mm 16mm 18mm 16mm; }
html { direction: rtl; }
body { font-family: 'Amiri', serif; color: #1b1712; margin: 0; }
h1, h2, h3, .meta, .lbl, .k { font-family: 'Tajawal', sans-serif; }
.film { page-break-before: always; }
.film:first-of-type { page-break-before: auto; }
.cover { text-align: center; padding-top: 50mm; }
.cover h1 { font-size: 30pt; margin: 0 0 6mm; }
.cover p { font-size: 15pt; line-height: 2; margin: 0; }
.meta { color: #6d6254; font-size: 11pt; margin: 0 0 6mm; }
h2 { font-size: 22pt; margin: 0 0 1mm; }
.seg { margin: 0 0 6mm; break-inside: avoid; }
.num { font-family: 'Tajawal', sans-serif; color: #a08c6b; font-size: 11pt; }
.clean .txt { font-size: 21pt; line-height: 2.25; }
.perf .txt { font-size: 18pt; line-height: 2.15; background: #f7f3ea; padding: 2mm 4mm; border-right: 3px solid #b79a62; }
.perf .k { font-size: 10.5pt; color: #3d362c; line-height: 1.7; margin-top: 1.5mm; }
.perf .k b { color: #7a5c22; }
b.em { color: #8a3b12; }
.p1 { color: #b59a6a; font-family: 'Tajawal'; font-weight: 700; padding: 0 1.2mm; }
.p2 { color: #b0662b; font-family: 'Tajawal'; font-weight: 700; padding: 0 1.4mm; }
.p3 { color: #fff; background: #8a3b12; font-family: 'Tajawal'; font-size: 9pt; border-radius: 3px; padding: 0 1.6mm; margin: 0 1.2mm; vertical-align: middle; }
.legend { font-family: 'Tajawal'; font-size: 11pt; line-height: 2; border: 1px solid #ddd2bd; padding: 3mm 5mm; margin: 6mm 0; text-align: right; }
.silent { font-family: 'Tajawal'; color: #8a7c66; font-size: 13pt; }
.guide { font-family: 'Tajawal'; font-size: 11.5pt; line-height: 1.9; text-align: right; }
.guide li { margin-bottom: 1mm; }
"""


def html_marked(marked):
    s = html.escape(marked)
    s = s.replace("///", "\x01").replace("//", "\x02").replace("/", "\x03")
    s = re.sub(r"\*\*(.+?)\*\*", r'<b class="em">\1</b>', s)
    s = s.replace("\x01", '<span class="p3">صمت</span>')
    s = s.replace("\x02", '<span class="p2">‖</span>')
    s = s.replace("\x03", '<span class="p1">|</span>')
    return s


RECORDING_GUIDE = [
    "سجّل كل فيلم في ملف مستقل باسمه أو رقمه (01، 02 ...). يكفي تطبيق المسجل في الجوال، بأعلى جودة متاحة (WAV أو M4A).",
    "اختر غرفة صغيرة فيها أثاث قماشي أو ملابس معلقة، وأطفئ المكيف والمروحة، وأبعد الجوال عن الثلاجة والشارع.",
    "ضع الجوال على بعد 15 إلى 20 سم من فمك، ومائلًا قليلًا عن اتجاه النفَس حتى لا تنفجر حروف الباء والتاء.",
    "اترك 3 ثوانٍ صمتًا في بداية كل ملف قبل أن تتكلم: أستعملها لتنقية الضجيج.",
    "اقرأ المقطع كاملًا ثم اسكت ثانيتين. إن أخطأت فأعد المقطع كله من أوله بعد ثانيتين، وسأختار أفضل نسخة. لا تقل «إعادة» ولا تقطع التسجيل.",
    "التوقيت المكتوب تقديري. اقرأ بإيقاعك الطبيعي وبالوقفات المرسومة، وأنا أعيد ضبط القطع والتوقيت على أدائك الحقيقي.",
    "قف على أواخر الجمل بالسكون كما هو معتاد في الإلقاء، والتزم بالتشكيل داخل الجمل.",
    "لا تقرأ الأرقام وأرقام البلاغات: تظهر مكتوبة على الشاشة.",
    "سجّل نسختين كاملتين لكل فيلم إن أمكن (الثانية أبطأ قليلًا)، وأرسل الملفات هنا في المحادثة.",
]


def html_doc(kind):
    css = CSS % {"fonts": str(FONTS)}
    parts = [f"<!DOCTYPE html><html lang='ar' dir='rtl'><head><meta charset='utf-8'><style>{css}</style></head><body>"]
    title = "نصوص التعليق الصوتي للتسجيل" if kind == "clean" else "نصوص الأداء: التوقيت والوقفات والنبرة"
    parts.append("<section class='cover'>")
    parts.append(f"<h1>{title}</h1>")
    parts.append(f"<p>{html.escape(DATA['project'])}</p>")
    parts.append(f"<p>{html.escape(DATA['author'])} · {html.escape(DATA['college'])}</p>")
    if kind == "perf":
        parts.append("<div class='legend'><b>الرموز:</b> "
                     "<span class='p1'>|</span> وقفة قصيرة (نصف ثانية) · "
                     "<span class='p2'>‖</span> وقفة متوسطة (ثانية) · "
                     "<span class='p3'>صمت</span> صمت درامي (ثانيتان) · "
                     "<b class='em'>كلمة ملونة</b> تُؤكَّد بضغط خفيف وإطالة يسيرة، لا برفع الصوت.</div>")
    parts.append("<ol class='guide'>" + "".join(f"<li>{html.escape(g)}</li>" for g in RECORDING_GUIDE) + "</ol>")
    parts.append("</section>")
    for f in DATA["films"]:
        speech, body, total = totals(f)
        parts.append(f"<section class='film {kind}'>")
        parts.append(f"<h2>{f['n']}. {html.escape(f['title'])}</h2>")
        parts.append(f"<p class='meta'>{html.escape(f['track_no'])}: {html.escape(f['track'])} — {html.escape(f['track_sub'])} · "
                     f"الكلام نحو {round(speech)} ثانية · الفيلم نحو {round(total)} ثانية</p>")
        for i, s in enumerate(f["segments"], 1):
            parts.append("<div class='seg'>")
            if kind == "clean":
                if is_silent(s):
                    parts.append(f"<div class='silent'><span class='num'>({i})</span> — صمت —</div>")
                else:
                    txt = html.escape(clean(s["marked"])).replace("\n", "<br>")
                    parts.append(f"<div class='txt'><span class='num'>({i})</span> {txt}</div>")
            else:
                parts.append(f"<div class='num'>المقطع {i} · {mmss(s['t'][0])}–{mmss(s['t'][1])}</div>")
                if is_silent(s):
                    parts.append(f"<div class='silent'>{html.escape(s['marked'])}</div>")
                else:
                    parts.append(f"<div class='txt'>{html_marked(s['marked'])}</div>")
                    parts.append(f"<div class='k'><b>النبرة:</b> {html.escape(s['tone'])} · <b>السرعة:</b> {html.escape(s['pace'])} "
                                 f"(≈ {speech_seconds(s['marked']):.0f} ث)<br><b>الأداء:</b> {html.escape(s['perf'])}<br>"
                                 f"<b>على الشاشة:</b> {html.escape(s['picture'])}</div>")
            parts.append("</div>")
        parts.append("</section>")
    parts.append("</body></html>")
    return "\n".join(parts)


def write_pdfs(paths):
    """Print HTML to PDF with the preinstalled Node Playwright + Chromium."""
    import subprocess
    js = (
        "const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();"
        "const p=await b.newPage();const jobs=JSON.parse(process.argv[1]);"
        "for(const [h,o] of jobs){await p.goto('file://'+h);await p.waitForTimeout(400);"
        "await p.pdf({path:o,format:'A4',printBackground:true,"
        "margin:{top:'16mm',bottom:'18mm',left:'16mm',right:'16mm'}});}await b.close();})();"
    )
    jobs = json.dumps([[str(h), str(o)] for h, o in paths])
    subprocess.run(["node", "-e", js, jobs], check=True)


def main():
    scripts = ROOT / "scripts"
    (scripts / "pdf").mkdir(parents=True, exist_ok=True)
    for f in DATA["films"]:
        d = film_dir(f)
        d.mkdir(parents=True, exist_ok=True)
        (d / "README.md").write_text(md_package(f), encoding="utf-8")
        (d / "vo_clean.txt").write_text(vo_clean_txt(f), encoding="utf-8")

    head = ["# نصوص التعليق الصوتي — نسخة القراءة النظيفة",
            f"{DATA['project']} · {DATA['author']}", ""]
    (scripts / "VO_clean_all.md").write_text(
        "\n".join(head) + "\n" + "\n\n---\n\n".join(md_clean(f) for f in DATA["films"]) + "\n", encoding="utf-8")

    head = ["# نصوص الأداء — التوقيت والوقفات والنبرة",
            f"{DATA['project']} · {DATA['author']}", "",
            "**الرموز:** `|` وقفة قصيرة (نصف ثانية) · `‖` وقفة متوسطة (ثانية) · `⏸⏸` صمت درامي (ثانيتان) · **الخط العريض** كلمة تُؤكَّد بضغط خفيف، لا برفع الصوت.", "",
            "## طريقة التسجيل"] + [f"{i}. {g}" for i, g in enumerate(RECORDING_GUIDE, 1)] + [""]
    (scripts / "VO_performance_all.md").write_text(
        "\n".join(head) + "\n" + "\n\n---\n\n".join(md_performance(f) for f in DATA["films"]) + "\n", encoding="utf-8")

    for f in DATA["films"]:
        speech, body, total = totals(f)
        print(f"{f['n']}. {f['title']}: speech≈{speech:.0f}s  body={body:.0f}s  total≈{total:.0f}s  words={sum(words(s['marked']) for s in f['segments'])}")

    if "--no-pdf" not in sys.argv:
        jobs = []
        for kind, name in (("clean", "01_نصوص_التسجيل_النظيفة"), ("perf", "02_نصوص_الأداء_والتوقيت")):
            hp = scripts / "pdf" / f"{kind}.html"
            hp.write_text(html_doc(kind), encoding="utf-8")
            jobs.append((hp, scripts / "pdf" / f"{name}.pdf"))
        write_pdfs(jobs)
        for hp, _ in jobs:
            hp.unlink()
        print("PDFs:", ", ".join(str(p.name) for _, p in jobs))


if __name__ == "__main__":
    main()
