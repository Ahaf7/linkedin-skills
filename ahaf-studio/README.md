# استوديو نَفَقْ | NFQ — ابدأ هنا

نظام إنتاج قناة **نَفَقْ | NFQ** (كانت AHAF Documentary؛ الهوية في `docs/brand.md`، والصوت في `docs/sound.md`): فيديوهات وثائقية عربية مرسومة (2D)، من البحث إلى ملف MP4 جاهز وحزمة النشر.
هذا مشروع مستقل يشارك المستودع فقط، وليس جزءًا من حزمة المهارات.

## أين أجد ماذا (الأقسام الخمسة عشر)
| القسم | المكان |
|---|---|
| 1. ابدأ هنا | هذا الملف، وملف التشغيل للوكيل `CLAUDE.md` |
| 2. الرؤية والهوية التحريرية | `docs/editorial.md` |
| 3. السياسات (قائمة فحص) | `docs/checklist.md` |
| 4. أدوات الذكاء الاصطناعي ومسار العمل | `docs/workflow.md` |
| 5. أفكار المحتوى | `docs/ideas.md` |
| 6. البحث والمصادر | `projects/<slug>/research/` (ملف البحث، مصفوفة الادعاء والدليل، المصادر) |
| 7. النصوص | `projects/<slug>/script.md` (يولَّد من `project.json`) |
| 8. الصوت والتعليق | `docs/voice.md`، `lexicon/pronunciation.json`، `tools/voice.py` |
| 9. الأسلوب البصري وRemotion | `docs/brand.md`، `docs/visual-references.md`، `engine/` |
| 10. الغلاف والهوية | `docs/brand.md`، `engine/src/Cover.tsx` |
| 11. النشر والمراجعة | `projects/<slug>/publish/package.md`، `projects/<slug>/production-report.md` |
| 12. المراجعة الأسبوعية | `docs/weekly-review.md` |
| 13. سجل التحسين | `docs/improvement-log.md` |
| 14. مكتبة الأصول | `docs/assets.md`، `engine/src/library/` |
| 15. محرك الإنتاج | `tools/ahaf.py`، `engine/` |

## التشغيل
```bash
bash ahaf-studio/setup.sh                                     # مرة واحدة لكل بيئة
PY=/home/user/ahaf-venv/bin/python
$PY ahaf-studio/tools/voice.py build container-box            # الصوت (مخزَّن مؤقتًا لكل عبارة)
$PY ahaf-studio/tools/ahaf.py all container-box --preview     # معاينة 540p
$PY ahaf-studio/tools/ahaf.py all container-box               # النسخة النهائية 1080×1920
$PY ahaf-studio/tools/ahaf.py cover container-box             # الغلاف
```
المخرجات في `projects/<slug>/out/`. هذا المجلد لا يُرفع إلى Git، لأن المستودع عام.

**شعار القناة:** ضعه في `engine/public/brand/ahaf-logo.png` (دائرة بخلفية شفافة). هذا المجلد لا يُرفع إلى Git أيضًا، وإن غاب الملف يظهر في الختام والغلاف اسم AHAF مكتوبًا بدل الشعار.

للمعاينة التفاعلية: `cd ahaf-studio/engine && npx remotion studio src/index.ts`، ثم اختر التركيبة «Short».
