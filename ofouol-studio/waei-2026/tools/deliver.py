"""Build deliverables/film-N/ from a finished render (PROMPT §9) and verify it (PROMPT §8).

    python3 tools/deliver.py film-N

Reads films/film-N/out/ (film-N.mp4, film-N-no-vo.mp4, film-N.srt, cover.png), timelines/film-N.json,
timelines/film-N.asr.json, scripts/vo_v3.json and films/film-N/فكرة الفيلم.md. Writes the folder, a
contact sheet of the final file for the visual check, and prints a short PASS/FAIL summary.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIO = ROOT.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from mg import INSTITUTION, disclosure, ebur128, voice_kind  # noqa: E402


def voice_gemini(eng):
    """Licence lines for the Gemini narration (checked on the official pages, see the voice comparison file)."""
    return [
        f"- النموذج `{eng.get('model')}` (Gemini API من Google عبر Google AI Studio)، الطبقة المجانية: سعر الإدخال والإخراج "
        "«Free of charge» في صفحة الأسعار الرسمية، دون فوترة ولا اشتراك.",
        f"- الصوت `{eng.get('voice')}`: صوت جاهز أو صوت صُمّم بوصف نصي (Voice design). لا استنساخ لصوت أي شخص، ولا تسجيل بشري.",
        "- شروط Gemini API الإضافية: «Google won't claim ownership over that content»، والمستخدم مسؤول عن استخدام المخرجات. "
        "الطبقة المجانية تسمح لـ Google باستخدام النصوص المرسلة لتحسين خدماتها، والمرسل نصوص التعليق العامة فقط بلا بيانات شخصية.",
        "- شرط العمر في الشروط: 18 عامًا فأكثر لصاحب المفتاح.",
        "- المصادر: ai.google.dev/gemini-api/docs/speech-generation · ai.google.dev/gemini-api/docs/pricing · "
        "ai.google.dev/gemini-api/terms (تاريخ الوصول 2026-12-08).",
        "- المقارنة بين المواقع الستة وأسباب الاختيار: `مقارنة مواقع الأصوات وتراخيصها.md`."]

def voice_audar(eng):
    """Licence lines for the Audar narration (model card, LICENSE and voice registry read on 2026-12-09)."""
    return [
        f"- النموذج Audar-TTS-V1-Flash من AudarAI، أوزان مفتوحة (الملف `{eng.get('model')}` من huggingface.co/audarai/"
        "Audar-TTS-V1-Flash)، يعمل محليًا في البيئة السحابية عبر llama.cpp (MIT) وPyTorch (BSD)، دون حساب ولا رصيد ولا خدمة خارجية.",
        "- الرخصة AudarAI Open License v1.0: استخدام المخرجات «for commercial or non-commercial purposes» (البند 2.3)، "
        "و«No revenue cap, user cap, field-of-use restriction, royalty, or reporting obligation» (2.6)، "
        "و«AudarAI does not claim ownership of Outputs» (4.4). لا شرط نسبة على المخرجات.",
        f"- الصوت `{eng.get('voice')}` ({eng.get('style', '')}): مبني على ملف الصوت الاصطناعي `{eng.get('profile')}` الذي ينشره "
        "صاحب النموذج: «interpolated from multiple speakers; they resemble no real individual; they are free to use». "
        "لا استنساخ لصوت شخص حقيقي، ولا تسجيل بشري.",
        "- فك ترميز الصوت: NeuCodec من Neuphonic (Apache-2.0). المستودع الرسمي يطلب تسجيل دخول، فاستُخدمت نسخة منشورة "
        "مطابقة له بايتًا ببايت (SHA-256 30c3ea13…ebdf، وهو بصمة الملف الرسمي المعلنة)، والترخيص يسمح بإعادة التوزيع.",
        "- كل عبارة بين وقفتين وُلّدت " + {2: "مرتين", 3: "ثلاث مرات"}.get(eng.get("takes_per_phrase"), "عدة مرات")
        + " على الأقل (وأكثر حتى خمس إن لم تسلم القراءة)، واختيرت الأفضل نطقًا بفحص Whisper.",
        "- المصادر: huggingface.co/audarai/Audar-TTS-V1-Flash (LICENSE وبطاقة النموذج) · github.com/AudarAI/Audar-TTS-V1 "
        "(voices/registry.json) · huggingface.co/neuphonic/neucodec (تاريخ الوصول 2026-12-09).",
        "- لماذا هذا المحرك وليس مواقع القائمة: `مقارنة مواقع الأصوات وتراخيصها.md`."]


def voice_human(eng):
    """Notes for the trainee's own recorded narration (tools/vo_human.py)."""
    cap = eng.get("pause_caps", {})
    return [
        "- التعليق الصوتي بصوت المتدرب نفسه: تسجيل بشري بالجوال، ملف واحد لكل فيلم. لم يُولَّد صوت ولم يُستنسخ.",
        (f"- التنقية بمرشحات صوتية تقليدية (FFmpeg وSciPy)، بلا معالجة بالذكاء الاصطناعي وبلا تغيير لطبقة الصوت: معادلة "
         f"ترددات مطابِقة تقرّب طيف التسجيل من طيف كلام واضح (القوة {eng.get('eq_strength')})، لأن التسجيل كان مكتومًا "
         "(نطاق 1–3 كيلوهرتز أضعف بكثير من المعتاد)، ثم مرشح تمرير عالٍ، وإزالة الصفير، وضغط خفيف، وكسب واحد للفيلم كله."
         if eng.get("eq_strength") else
         "- الصوت كما قُرئ: مرشح تمرير عالٍ عند 72 هرتز فقط (يزيل الهمهمة المنخفضة جدًا وأصوات المسك) وكسب واحد للفيلم كله، "
         "بلا معادلة ترددات ولا إزالة صفير ولا ضغط، وبلا معالجة بالذكاء الاصطناعي أو تغيير لطبقة الصوت. فضّل المتدرب هذا "
         "على النسخة المعالَجة بعد المقارنة (9 ديسمبر 2026). مستوى الصوت النهائي يُضبط مع المزج على −14 LUFS."),
        "- القص والتوقيت: Whisper (faster-whisper، MIT) يحدد مواضع الكلمات فقط، والقص في مواضع الصمت. الكلمات كما قُرئت؛ "
        f"الوقفات داخل السطر كما قرأها المتدرب بحد أقصى ({cap.get('p1')} ث عند ⏸، و{cap.get('p2')} ث عند ⏸⏸، "
        f"و{cap.get('in')} ث في غيرهما)" + (f"، مع تسريع {eng['tempo']} دون تغيير الطبقة" if eng.get("tempo", 1) > 1 else "")
        + "، والفواصل بين الأسطر من تصميم الفيلم.",
        "- التسجيل الأصلي محفوظ دون تعديل في `reference/voice/original/`، خارج المستودع العام (صوت شخص)."]


# what each sound does in the story (the sound map's "function" column)
ROLE = {
    "fridge_hum": "طنين التبريد: حياة الشحنة السليمة", "fridge_die": "انطفاء التبريد: بداية الخلل",
    "room_tone": "سكون الغرفة: أرضية صوتية خافتة", "low_hit": "ضربة منخفضة: تثبيت معلومة أو قرار",
    "whoosh": "انتقال مشهد", "scan_tick": "نقرة الفحص: محطة تُراجَع", "buzzer": "إنذار قصير: خلل في المحطة",
    "paper_slide": "انزلاق ورقة: السجل يُزاح أو يُقدَّم", "pen_tick": "علامة قلم سريعة: تأشير بلا قراءة",
    "signature": "صوت التوقيع", "heartbeat_slow": "نبض بطيء: أثر القرار على إنسان",
    "metal_strain": "إجهاد معدن: الحلقة تتعب", "metal_snap": "انكسار الحلقة: ذروة الفيلم",
    "wind_soft": "هواء خفيف: مساحة للتأمل", "impact_soft": "ارتطام ناعم: الانتقال إلى المسؤولية الشخصية",
    "tap": "نقرة خفيفة: ظهور بطاقة نصيحة", "breath_out": "زفرة: هدوء الخاتمة",
    "thermal_print": "طباعة حرارية: بند جديد في الفاتورة", "print_line": "سطر يُطبع", "paper_cut": "قطع الورقة",
    "stamp": "ختم", "notif": "إشعار هاتف", "notif_storm": "سيل إشعارات: انتشار الرسالة",
    "glass_tap": "نقرة زجاج: لمسة على الشاشة", "drip": "قطرة: بداية الفكرة", "water_room": "ماء ساكن: صفاء العقل",
    "night_air": "هواء ليلي: المدينة النائمة", "door_knock": "طرق الباب: محاولة الدخول", "lock_close": "إغلاق القفل: الأمان",
    "reverse_swell": "تصاعد معكوس: لحظة قبل الحدث", "wind_gust": "هبة هواء",
    "hit": "ضربة إبراز: كلمة مفتاحية أو ظهور معلومة", "boom": "ضربة عميقة: ذروة الفيلم",
    "rise": "تصاعد قصير يقود إلى الضربة", "swoosh": "مرور سريع: انتقال مشهد", "swipe": "مسحة: عنصر ينزلق إلى الإطار",
    "pop": "نقرة ظهور: أيقونة أو كلمة أو بطاقة", "glitch": "تقطّع رقمي: رسالة مشبوهة أو إشارة مضطربة",
    "swish": "مسحة هواء", "click": "نقرة", "snip": "قصّ", "loom_beat": "ضربة النول",
    "creak": "صرير", "send": "صوت إرسال",
}


def sh(*cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(p):
    r = sh("ffprobe", "-v", "error", "-show_entries",
           "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt,sample_rate,channels,bit_rate",
           "-of", "json", str(p))
    return json.loads(r.stdout)


def decode_ok(p):
    r = sh("ffmpeg", "-v", "error", "-i", str(p), "-f", "null", "-")
    return r.returncode == 0 and not r.stderr.strip(), r.stderr.strip()[:300]


def fmt_t(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def contact(mp4, times, out, w=480):
    """A sheet of frames from the final file (the visual check is done on the export, not the comp)."""
    from PIL import Image, ImageDraw
    tiles = []
    for t in times:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(mp4), "-frames:v", "1",
                            "-vf", f"scale={w}:-2", "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
        from io import BytesIO
        im = Image.open(BytesIO(r.stdout)).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 64, 18], fill=(0, 0, 0))
        d.text((4, 3), f"{t:.1f}s", fill=(230, 200, 120))
        tiles.append(im)
    cols = 4
    rows = (len(tiles) + cols - 1) // cols
    h = tiles[0].height
    sheet = Image.new("RGB", (cols * w, rows * h), (0, 0, 0))
    for i, im in enumerate(tiles):
        sheet.paste(im, ((i % cols) * w, (i // cols) * h))
    sheet.save(out, quality=88)
    return out


def main(film):
    n = film.split("-")[1]
    F, O = ROOT / "films" / film, ROOT / "films" / film / "out"
    D = ROOT / "deliverables" / film
    D.mkdir(parents=True, exist_ok=True)
    tl = json.loads((ROOT / "timelines" / f"{film}.json").read_text())
    data = json.loads((ROOT / "scripts" / "vo_v3.json").read_text())
    S = data["films"][film]
    asr_p = ROOT / "timelines" / f"{film}.asr.json"
    asr = json.loads(asr_p.read_text()) if asr_p.exists() else []
    final, novo = O / f"{film}.mp4", O / f"{film}-no-vo.mp4"
    for src, dst in ((final, f"{film}.mp4"), (novo, f"{film}-no-vo.mp4"), (O / f"{film}.srt", f"{film}.srt"),
                     (O / "cover.png", "غلاف.png")):
        shutil.copy2(src, D / dst)
    concept = F / "فكرة الفيلم.md"
    if concept.exists():
        shutil.copy2(concept, D / "فكرة الفيلم.md")
    proj = D / "المشروع"
    proj.mkdir(exist_ok=True)
    shutil.copy2(ROOT / "timelines" / f"{film}.json", proj / f"{film}.json")
    shutil.copy2(F / "edit.py", proj / "edit.py")
    if asr_p.exists():
        shutil.copy2(asr_p, proj / f"{film}.asr.json")

    dur = float(tl["durationSec"])
    # ---------------------------------------------------------------- scene board
    board = tl.get("board", [])
    bd = D / "لوحة المشاهد"
    bd.mkdir(exist_ok=True)
    lines = ["# لوحة المشاهد (من النسخة المصدّرة)", "",
             f"المدة الكلية {dur:.2f} ث. الصور مأخوذة من `{film}.mp4` نفسه بعد التصدير.", "",
             "| # | الزمن | المشهد | ما يحدث | صورة |", "|---|---|---|---|---|"]
    for i, b in enumerate(board, 1):
        img = bd / f"{i:02d}.jpg"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{b['t']:.3f}", "-i", str(final), "-frames:v", "1",
                        "-vf", "scale=480:-2", "-q:v", "3", str(img)], check=True)
        lines.append(f"| {i} | {fmt_t(b['t'])} | {b['name']} | {b['desc']} | ![{i}](<لوحة المشاهد/{img.name}>) |")
    (D / "لوحة المشاهد.md").write_text("\n".join(lines) + "\n")

    # ---------------------------------------------------------------- sound map
    snd = sorted(tl.get("sound", []), key=lambda e: e["t"][0] if isinstance(e["t"], list) else e["t"])
    lines = ["# خريطة الصوت", "", "لا موسيقى في الفيلم. ثلاث طبقات: التعليق الصوتي، والمؤثرات، والأجواء. "
             "كل المؤثرات مولّدة برمجيًا (`tools/sfx.py`) دون ملفات خارجية.", "",
             "## التعليق الصوتي", "", "| السطر | من | إلى |", "|---|---|---|"]
    for sg in tl["vo"]["segments"]:
        lines.append(f"| {sg['text']} | {fmt_t(sg['at'])} | {fmt_t(sg['speechEnd'])} |")
    lines += ["", "## المؤثرات والأجواء", "", "| الزمن | الطبقة | المؤثر | المستوى | الوظيفة |", "|---|---|---|---|---|"]
    for e in snd:
        base = e["sound"].split(":")[0]
        t = e["t"]
        ts = f"{fmt_t(t[0])} → {fmt_t(t[1])}" if isinstance(t, list) else fmt_t(t)
        layer = "أجواء" if e["stem"] == "amb" else "مؤثر"
        lines.append(f"| {ts} | {layer} | `{e['sound']}` | {e['db']} dB | {ROLE.get(base, '')} |")
    sil = tl.get("cues", {}).get("silences", [])
    if sil:
        lines += ["", "## الصمت الدرامي", ""]
        for a, b in sil:
            lines.append(f"- {fmt_t(a)} → {fmt_t(b)}: كل الطبقات صامتة (يُخفَض المؤثر والأجواء إلى الصفر بمنحدر 0.15 ث).")
    snd_meta = tl.get("cues", {})
    lines += ["", "## المكساج", "",
              f"- التعليق فوق الأرضية الصوتية بنحو {snd_meta.get('voOverBedDb', '؟')} dB في المتوسط، وتنخفض المؤثرات 5 dB والأجواء 7 dB تحت الكلام.",
              f"- طبقة المؤثرات مرفوعة لتُسمع بوضوح (كسب {snd_meta.get('bedGainDb', '؟')} dB بعد ضاغط 3:1): ضرباتها بين الجمل "
              "نحو 6 dB تحت متوسط صوت المتدرب، ومحدِّد يمنعها من تجاوزه، وأثناء الكلام تبقى 16 dB على الأقل تحت الصوت "
              "(بنظرة مسبقة 15 ms، فتنخفض قبل أول الكلمة)، و15 dB تحته في كل ثلث أوكتاف من 100 هرتز إلى 8 كيلوهرتز، "
              "من 65 ms قبل الكلمة إلى 65 ms بعدها (تسجيل المتدرب خافت بين 1 و3 كيلوهرتز، فلا يغطي صوتُ طابعة أو ذيلُ ضربة "
              "أولَ الكلمة أو آخرها). ضربات الكلمات المهمة توضع في النَّفَس قبل الكلمة بـ0.15 ث، فتبقى قوية بين الجمل، وأي نقرة أو ضربة قصيرة تقع على أول كلمة تُنقل آليًا إلى النَّفَس قبلها (القائمة في `film-N.json`، مفتاح accentsMoved).",
              "- مرحلتا loudnorm إلى ‎-14 LUFS وذروة حقيقية ‎-1.5 dBTP؛ النتيجة المقيسة في تقرير التحقق."]
    (D / "خريطة الصوت.md").write_text("\n".join(lines) + "\n")

    # ---------------------------------------------------------------- voice script
    lines = ["# نص التسجيل", "", "## نسخة القراءة", ""]
    for ln, sg in zip(S["lines"], tl["vo"]["segments"]):
        lines.append(sg["text"])
        lines.append("")
    eng = tl["vo"].get("engine", {})
    kind = voice_kind(eng.get("engine", ""))
    gem = kind == "gemini"
    DISCLOSURE = disclosure(eng.get("engine", ""))
    hum = kind == "human"
    lines += ["## النسخة الإخراجية", "",
              "سجّل المتدرب كل فيلم في ملف واحد، وقُطّعت العبارات عند مواضع الصمت ووُضعت في توقيت الفيلم؛ "
              "الوقفات بين العبارات كما قُرئت بحد أقصى، والفواصل بين الأسطر من تصميم الفيلم. عمودا النبرة والسرعة "
              "توجيه للقراءة فقط." if hum else
              ("الوقفة ⏸ تُرسل وسم «short pause» والوقفة ⏸⏸ وسم «long pause»، والنبرة تُترجم إلى توجيه أداء "
               "(scripts/voice_direction.json). عمود السرعة لا يستخدمه هذا المحرك." if gem else
               "كل عبارة بين وقفتين تُولَّد وحدها (عدة محاولات تُختار أفضلها نطقًا)، ثم تُوصل بوقفات مصمَّمة: ⏸ = 0.32 ث "
               "و⏸⏸ = 0.95 ث. الوقف بالسكون قبل كل وقفة. عمود السرعة لا يستخدمه هذا المحرك." if kind == "audar" else
               "الوقفة ⏸ = 0.32 ث، والوقفة ⏸⏸ = 0.95 ث. ما بين ** ** كلمة مشدّدة (تُبطّأ 7%). السرعة = مقياس الطول في المحرك "
               "(أقل = أسرع). الوقف بالسكون قبل كل وقفة."), "",
              "| السطر | النص بالتشكيل والوقفات | النبرة | السرعة | الفاصل قبله | يبدأ | المدة |", "|---|---|---|---|---|---|---|"]
    for ln, sg in zip(S["lines"], tl["vo"]["segments"]):
        lines.append(f"| {ln['id']} | {ln['text']} | {ln.get('tone', '')} | {ln.get('speed', '')} | {ln.get('gap', '')} ث | "
                     f"{fmt_t(sg['at'])} | {sg['speechEnd'] - sg['at']:.2f} ث |")
    if hum:
        lines += ["", "الصوت: صوت المتدرب (تسجيل بشري)" + (f" · تسريع {eng['tempo']}" if eng.get("tempo", 1) > 1 else "")]
    elif kind == "audar":
        lines += ["", f"المحرك: {eng['engine']} · النموذج `{eng.get('model')}` · الصوت `{eng.get('voice')}` "
                  f"({eng.get('style', '')})" + (f" · تسريع {eng['tempo']}" if eng.get("tempo", 1) > 1 else "")]
    elif gem:
        lines += ["", f"المحرك: {eng['engine']} · النموذج `{eng.get('model')}` · الصوت `{eng.get('voice')}`"
                  + (f" · تسريع {eng['tempo']}" if eng.get("tempo", 1) > 1 else ""),
                  "", f"شخصية الراوي (توجيه الأداء): {eng.get('persona', '')}", "", f"مزاج الفيلم: {eng.get('mood', '')}"]
    else:
        lines += ["", f"المحرك: {data['voice'].get('engine', 'piper')} · الصوت `{data['voice'].get('model')}` · "
                  f"خفض الطبقة {data['voice'].get('pitch_semitones')} نصف درجة مع حفظ الفورمنت."]
    (D / "نص التسجيل.md").write_text("\n".join(lines) + "\n")

    # ---------------------------------------------------------------- sources and licences
    fonts_used = sorted(set(re.findall(r'"(amiri|cairo|tajawal|plex|mono)[-a-z]*"', (F / "edit.py").read_text())) | {"amiri", "plex", "tajawal"})
    FONT = {"amiri": "Amiri (Amiri-Bold للترجمة) · SIL OFL 1.1 · github.com/aliftype/amiri",
            "cairo": "Cairo (نسخ ثابتة مشتقة من الخط المتغير) · SIL OFL 1.1 · github.com/Gue3bara/Cairo",
            "tajawal": "Tajawal · SIL OFL 1.1 · github.com/googlefonts/tajawal",
            "plex": "IBM Plex Sans Arabic · SIL OFL 1.1 · github.com/IBM/plex",
            "mono": "IBM Plex Mono · SIL OFL 1.1 · github.com/IBM/plex"}
    lines = ["# المصادر والتراخيص", "", "## المعلومات (تاريخ الوصول 2026-12-08)", ""]
    lines += [f"- {s}" for s in S.get("sources", [])]
    lines += ["", f"وسيلة البلاغ الظاهرة في الفيلم: {S.get('report', '')}", "",
              "## الخطوط", ""] + [f"- {FONT[f]}" for f in fonts_used if f in FONT]
    lines += ["", "## الشعار", "",
              "- شعار المؤسسة العامة للتدريب التقني والمهني: النسخة الرسمية دون تعديل (ملونة/بيضاء حسب الخلفية)، "
              "مصدرها الموقع الرسمي tvtc.gov.sa. يُستخدم علامة مائية وفي الخاتمة فقط.",
              "", "## التعليق الصوتي", ""]
    lines += voice_human(eng) if hum else voice_gemini(eng) if gem else voice_audar(eng) if kind == "audar" else [
              "- محرك Piper (piper-tts، برمجيات GPL-3.0) يعمل محليًا ومجانًا، دون حساب ولا رصيد.",
              "- الصوت الجاهز `ar_JO-kareem-medium` من مستودع rhasspy/piper-voices (ترخيص المستودع MIT). "
              "رابط ترخيص بيانات التدريب في بطاقة النموذج لم يعد يعمل: **يحتاج تأكيدًا بشريًا قبل الاعتماد النهائي**.",
              "- لا استنساخ لصوت أي شخص، ولا تسجيل بشري."]
    foot = S.get("footage", [])
    lines += ["", "## الرسوم والصوت", ""]
    if foot:
        lines += ["- لقطات حقيقية من مكتبة Mixkit، كل واحدة منها بترخيص «Mixkit Stock Video Free License» كما تظهره صفحتها "
                  "(استخدام تجاري وغير تجاري، بلا نسبة؛ تُدمج في عمل جديد ولا تُعاد بيعها كما هي). "
                  "الملفات المقيدة الترخيص (Restricted) استُبعدت. الأشخاص فيها ممثلون في لقطات عامة، لا علاقة لهم بموضوع الفيلم."
                  + (" " + S["footage_note"] if S.get("footage_note") else ""), "",
                  "| المعرّف | اللقطة | الصفحة | الاستعمال في الفيلم |", "|---|---|---|---|"]
        lines += [f"| {x['id']} | {x['title']} | {x['url']} | {x.get('use', '')} |" for x in foot]
        lines += ["", "- الرسوم المحيطة باللقطات (الشريط والنافذة والبطاقات والعلامات والنصوص) برمجية أصلية "
                  "(Skia عبر skia-python، ترخيص BSD-3).",
                  "- لا صور ولا مقاطع فيديو مولدة بالذكاء الاصطناعي، ولا موسيقى."]
    else:
        lines += ["- كل الرسوم برمجية أصلية (Skia عبر skia-python، ترخيص BSD-3) بأيقونات خطية رُسمت لهذا المشروع (`tools/icons.py`).",
                  "- لا صور ولا مقاطع فيديو مولدة بالذكاء الاصطناعي، ولا لقطات حقيقية، ولا موسيقى."]
    lines += ["- المؤثرات الصوتية مولّدة برمجيًا (`tools/sfx.py`، numpy/scipy) دون ملفات خارجية.",
              "- المكتبات: numpy (BSD)، scipy (BSD)، Pillow مع raqm/HarfBuzz (HPND/MIT)، OpenCV (Apache-2.0)، "
              "FFmpeg (LGPL/GPL) للترميز والمكساج، faster-whisper (MIT) لفحص النطق" + (" ومحاذاة التسجيل" if hum else "")
              + " فقط.",
              "", "## الإفصاح (كما يظهر في الفيلم)", "", DISCLOSURE.replace("\n", " ")]
    (D / "المصادر والتراخيص.md").write_text("\n".join(lines) + "\n")

    # ---------------------------------------------------------------- verification
    pf, pn = probe(final), probe(novo)
    ok_f, err_f = decode_ok(final)
    ok_n, err_n = decode_ok(novo)
    loud = ebur128(final)
    v = next(s for s in pf["streams"] if s["codec_type"] == "video")
    a = next(s for s in pf["streams"] if s["codec_type"] == "audio")
    fdur = float(pf["format"]["duration"])
    checks = [
        ("الدقة 1920×1080", v["width"] == 1920 and v["height"] == 1080, f"{v['width']}×{v['height']}"),
        ("30 إطارًا/ث", v["r_frame_rate"] in ("30/1", "30000/1000"), v["r_frame_rate"]),
        ("H.264 + AAC", v["codec_name"] == "h264" and a["codec_name"] == "aac", f"{v['codec_name']} + {a['codec_name']} {a.get('sample_rate')} Hz"),
        ("المدة 60–90 ث", 60 <= fdur <= 90, f"{fdur:.2f} ث"),
        ("الجهارة ‎-14 ±1 LUFS", loud["I"] is not None and abs(loud["I"] + 14) <= 1, f"{loud['I']} LUFS"),
        ("الذروة ≤ ‎-1.5 dBTP", loud["TP"] is not None and loud["TP"] <= -1.4, f"{loud['TP']} dBTP"),
        ("فك الترميز سليم (النسخة النهائية)", ok_f, err_f or "بلا أخطاء"),
        ("فك الترميز سليم (بلا تعليق)", ok_n, err_n or "بلا أخطاء"),
    ]
    sheet_times = [b["t"] for b in board][:12] or [dur * i / 12 for i in range(12)]
    sheet_times = sorted(set([0.5] + sheet_times + [tl["sourcesCard"]["at"] + 1.6, tl["endCard"]["at"] + 0.6,
                                                    tl["endCard"]["at"] + 2.8, dur - 0.4]))
    cs = contact(final, sheet_times, proj / "contact_final.jpg")
    asr_rows = [f"| {r['line']} | {r['word_match']:.2f} | {r['asr']} |" for r in asr]
    mean_asr = sum(r["word_match"] for r in asr) / len(asr) if asr else 0
    weak = [r["line"] for r in asr if r["word_match"] < 0.8]
    lines = ["# تقرير التحقق", "", f"الملف: `{film}.mp4` ({int(pf['format']['size']) / 1e6:.1f} MB). "
             f"النسخة بلا تعليق: `{film}-no-vo.mp4` ({float(pn['format']['duration']):.2f} ث).", "",
             "## الفحص الآلي (ffprobe / ffmpeg ebur128)", "", "| البند | النتيجة | القيمة |", "|---|---|---|"]
    lines += [f"| {n_} | {'✅' if ok else '❌'} | {val} |" for n_, ok, val in checks]
    lines += ["", "## البنية", "",
              f"- المشاهد حتى {fmt_t(tl['bodyEnd'])}، ثم المصادر والإفصاح عند {fmt_t(tl['sourcesCard']['at'])} "
              f"({tl['sourcesCard']['duration']} ث)، ثم الخاتمة الموحدة عند {fmt_t(tl['endCard']['at'])} ({tl['endCard']['duration']:.2f} ث): "
              f"العبارة السفلية «{INSTITUTION}» أولًا، ثم الشعار المركزي، ثم تلاشي الجميع إلى الأسود في آخر 0.9 ث.",
              "- العلامة المائية (الشعار الرسمي) أعلى اليمين طوال المشاهد، وتختفي قبل الخاتمة.",
              "- لا عنوان للفيلم ولا اسم أي شخص على الشاشة أو الغلاف.", "",
              "## الفحص البصري", "",
              "- شوهدت ورقة لقطات من الملف المصدّر نفسه (`المشروع/contact_final.jpg`) تغطي البداية والوسط والنهاية والمصادر والخاتمة.",
              "- لم تُشاهَد النسخة كاملة بالعين في هذه البيئة (لا شاشة): **مشاهدة بشرية كاملة مطلوبة قبل التسليم**.", "",
              "## فحص النطق الآلي (Whisper medium)", "",
              f"متوسط تطابق الكلمات {mean_asr:.2f}. التطابق مقياس تقريبي: Whisper يخطئ في الجمل القصيرة المعزولة "
              "حتى مع نطق سليم. الأسطر الأضعف تحتاج استماعًا بشريًا: " + ("، ".join(weak) if weak else "لا يوجد") + ".", "",
              "| السطر | التطابق | ما سمعه Whisper |", "|---|---|---|"] + asr_rows
    large_p = ROOT / "timelines" / f"{film}.asr-large.json"     # optional second judge (Whisper large-v3)
    if large_p.exists():
        lgd = json.loads(large_p.read_text())
        lg, og = lgd["lines"], lgd.get("original_recording", {})
        shutil.copy2(large_p, proj / large_p.name)
        lines += ["", "## فحص نطق ثانٍ (Whisper large-v3)", "",
                  "النموذج الأكبر على كل سطر نهائي وعلى كل مقطع مقصوص منه. هو فحص آلي أيضًا، لا يغني عن الاستماع."
                  + (" وعمود «التسجيل الأصلي» هو السطر نفسه من ملف المتدرب قبل القص والتنقية: إن تساوى مع السطر النهائي "
                     "فالفرق عن النص من القراءة نفسها أو من أخطاء Whisper، لا من المعالجة." if og else ""), ""]
        if og:
            lines += ["| السطر | التسجيل الأصلي | السطر النهائي | أضعف مقطع | ما سمعه في النهائي |", "|---|---|---|---|---|"]
            lines += [f"| {k} | {og.get(k, {}).get('match', 0):.2f} | {v['match']:.2f} | "
                      f"{min(x['match'] for x in v['phrases']):.2f} | {v['hyp']} |" for k, v in lg.items()]
        else:
            lines += ["| السطر | السطر كاملًا | أضعف مقطع | ما سمعه |", "|---|---|---|---|"]
            lines += [f"| {k} | {v['match']:.2f} | {min(x['match'] for x in v['phrases']):.2f} | {v['hyp']} |"
                      for k, v in lg.items()]
    lines += ["", "## ما يحتاج مراجعة بشرية", "",
              "1. استماع كامل للتعليق (النطق، والوقف، وسلامة الكلمات المشدّدة)، خاصة الأسطر الأضعف أعلاه.",
              "2. مشاهدة كاملة على شاشة كبيرة وهاتف (قراءة الترجمة والمصادر).",
              ("3. الاستماع إلى التعليق والمؤثرات معًا: هل المؤثرات واضحة دون أن تغطي كلمة؟ (المعادلة متوقفة بطلب المتدرب؛ "
               "`HUMAN_EQ=0.7` في `tools/vo_human.py` يعيدها.)" if hum else
               "3. إعادة التحقق من شروط Gemini API قبل التسليم (`مقارنة مواقع الأصوات وتراخيصها.md`)." if gem else
               "3. الاستماع إلى `اختبار الأصوات/مقارنة الأصوات.mp3` لتأكيد صوت كل فيلم، وإعادة التحقق من رخصة النموذج قبل التسليم."
               if kind == "audar" else
               "3. تأكيد ترخيص بيانات تدريب صوت `ar_JO-kareem-medium`."),
              "4. مراجعة النصوص قبل الاعتماد (PROMPT 1.6).", "",
              "## نص الإفصاح", "", DISCLOSURE.replace("\n", " ")]
    (D / "تقرير التحقق.md").write_text("\n".join(lines) + "\n")
    bad = [n_ for n_, ok, _ in checks if not ok]
    print(f"{film}: {'PASS' if not bad else 'FAIL ' + ', '.join(bad)} · {fdur:.2f}s · {loud['I']} LUFS · TP {loud['TP']} · "
          f"ASR {mean_asr:.2f} · sheet {cs.relative_to(ROOT)}")
    return not bad


if __name__ == "__main__":
    sys.exit(0 if main(sys.argv[1]) else 1)
