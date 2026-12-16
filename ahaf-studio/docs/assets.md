# مكتبة الأصول القابلة لإعادة الاستخدام

كل ما صُنع للفيديو الأول ويُستعمل في الحلقات القادمة دون إعادة رسم. الكود في `engine/src/`، والأدوات في `tools/`.

## الشخصيات — `library/Figure.tsx`
- `Figure`: هيكل واحد لكل الشخصيات (High-Fidelity Stylized 2D)، بنسب حقيقية وملابس لها حجم ووجه بزاوية ثلاثة أرباع، مع رمش تلقائي وظل على الأرض.
- `POSES`: الوضعيات الجاهزة (stand وrelaxed وthink وpoint وshrug وwatch وwrite وpresent وcarryShoulder وcarryFront وhips وleanBack وsigh وwave). تمزجها `posesAt` بسلاسة، و`walk` دورة مشي.
- تعبيرات الوجه: neutral وsmile وworried وsurprised وthinking وtired وdetermined وtalk.
- `Outfit`: الملابس والقبعات (cap أو fedora) والشعر والوجه والأذنان والنظارة والحمّالات والأكمام المطوية وغيرها.
- `CAST`: الشخصيات الجاهزة: عمّال ميناء (3)، وماكلين بثلاث صور (1937 و1955 و1960s، من مرجع موثّق)، ومهندس من الحقبة.
- معاينة كل الشخصيات والوضعيات: Still باسم `Sheet` (`dev/Sheet.tsx`).

## الديكورات — `library/Harbor.tsx` و`library/Stage.tsx`
- `HarborSky`: سماء مرفأ بثلاث أوقات (day وdusk وevening)، مع أفق مدينة ورافعات وحركة اختلاف المنظور.
- `HullWall`: جدار سفينة بالألواح والمسامير والكوّات وآثار الصدأ وسور السطح.
- `Pier`: رصيف خشبي مع مِربط حبال (bollard) اختياري. `Spotlight`: بقعة ضوء.
- `NoirBg` و`BlueprintBg` و`PaperBg` و`DuskSky` و`Sea`.
- `Label` و`DateStamp` و`Captions` (ترجمة داخل المنطقة الآمنة) و`Watermark`.
- `Grade`: اللمسة السينمائية (اقتراب بطيء للكاميرا، وتظليل الأطراف، وحبيبات فيلم).

## المركبات والأشياء — `library/Vehicles.tsx` و`library/Objects.tsx`
- `ShipIdealX`: ناقلة T2 محوّلة، بمقاييس صحيحة. `ShipModern`: سفينة حاويات حديثة بأكوام ملوّنة.
- `Truck1930s`، و`TrailerBody` مع `Chassis` (صندوق ينفصل عن عجلاته).
- `Container`: حاوية فولاذ أو ألمنيوم بأي طول بالقدم وبنسب حقيقية.
- `CottonBale` و`Crate` و`Sack` و`Barrel` و`ClockFace` و`Paper` و`Stamp` و`Seal`.

## المنظر الجوي والقناة — `library/Canal.tsx` (منذ EP.001)
- `ShipTop`: سفينة حاويات من الأعلى بتخطيط «الجزيرتين»، ولون البدن وعدد الصفوف والحمولة قابلة للتغيير. `EverGivenTop`: نسختها المعاد رسمها لـEver Given.
- `CanalTop`: قناة في الصحراء من الأعلى (ضفتان، وطريق، وتموّج الماء، ومنطقة حفر حول المقدمة). `Dust`: عاصفة ترابية متحركة.
- `TugTop` (قاطرة)، و`DredgerTop` (كرّاكة بأنبوب عائم)، و`ExcavatorTop` (حفّارة بذراع يتحرك).
- `EverGivenSide` في `Vehicles.tsx`: منظر جانبي بالمقياس، واسم السفينة بخط Inter، بلا شعار شركة.

## سلسلة الإمداد — `library/Supply.tsx` (منذ EP.001)
- `QuayCrane` (رافعة رصيف)، و`Warehouse`، و`Factory` (بدخان متحرك)، و`TruckModern`، و`StoreShelf` (رف بنسبة نقص)، و`DelayClock` (شارة تأخير).

## الخرائط والبيانات — `library/Maps.tsx`
- `RegionMap` / `useRegion`: خريطة لأي منطقة مع رسم المسار تدريجيًا، و`Pin` بالعربية (من اليمين لليسار).
- `Globe`: كرة أرضية دوّارة مع خطوط الملاحة والموانئ. `PORTS` و`LANES` جاهزة.

## أنواع المشاهد (تُستدعى بالاسم في `project.json`)
`object-reveal`، `crowd-labor`، `character-memory`، `lift-idea`، `blueprint`، `map-route`، `bar-compare`، `document-global`، `size-compare`، `globe-network`، `cta`، `outro`.
ومنذ EP.001: `canal-hook`، `ship-growth`، `chokepoint-map`، `canal-grounding`، `supply-domino`، `paradox-funnel`، و`cta-question` (عام: يقرأ السؤال والخيارين من `onscreen`). والخاتمة `outro` تشغّل الخاتمة الرسمية نَفَقْ كما هي، والشعار الرسمي تحتها (`docs/brand.md`).

## الصوت والأدوات
- `tools/voice.py`: الراوي (Audar TTS محليًا، مجانًا)، وتقييم كل جملة بـWhisper، وذاكرة مؤقتة لكل جملة، وتحكم بالسرعة.
- `lexicon/pronunciation.json`: نطق الأسماء، وتصحيح ما يسمعه Whisper خطأً (`asr_alias`).
- `tools/sfx.py` و`tools/sfxgen.py`: مؤثرات صوتية مولّدة بالكود (بوق، ختم، نقرة، ارتطام حديد، عدّاد، ضجيج ميناء، ختام…) بلا أي رخص.
- **الهوية الصوتية لنَفَقْ** (`tools/nfqsound.py` و`docs/sound.md`): الشعار الصوتي `nfq_signature` (1.8 ث) وصوت الخاتمة `nfq_outro` (6.0 ث، متزامن مع الفيديو الرسمي)، ومجموعة الخاتمة الموحّدة الخفيفة في الشورتات منذ v5 (`nfq_closing_bed` و`nfq_glint` ونقرات `nfq_tap_*` و`nfq_chime` و`nfq_breath`). كلها مولّدة بالكود وملك للقناة. حُذف `ahaf_signature` القديم.
- **مشهد الخاتمة الموحّدة** `closing` (`engine/src/library/Closing.tsx`): الخاتمة الرسمية والطلب التفاعلي في مشهد واحد، ويعيد استخدام الأيقونات واليد من `Engage.tsx`.
- `tools/brandkit.py`: يبني كل مشتقات الهوية (نسخ الخاتمة 16:9 و9:16 والقصيرة، والنسخة الوسيطة، وصور الحساب، والملفات الصوتية) من الأصلين الرسميين دون تعديلهما.
- `tools/ahaf.py`: خط الإنتاج كاملًا (prep وrender وmix وassemble وsrt وqc وcover وdocs).
