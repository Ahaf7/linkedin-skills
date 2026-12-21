// نَفَقْ | NFQ brand configuration: the single source every template reads the channel identity from
// (name, slogan, palette, logo, outro, sonic logo). Adopted 2026-12-15 from the founder's official identity image
// and official outro. Palette measured on the identity image (k-means, docs/brand.md). The media files are
// git-ignored (public repo) and rebuilt by tools/brandkit.py from the two untouched originals.
export const BRAND = {
  name: {ar: 'نَفَقْ', arPlain: 'نفق', en: 'NFQ', full: 'نَفَقْ | NFQ'},
  handle: '@nfqdoc', // the channel's account name on every platform (founder, 2026-12-16: «الحسابات: Nfqdoc»)
  slogan: 'لكلِّ قصةٍ رواية، وهنا ستجدُ رواياتٍ شكّلتْ عالمَنا الحالي.',
  sloganLines: ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكّلتْ عالمَنا الحالي.'],
  // the slogan as spoken (vowelled, ⏸ pauses): the first half of the one closing (visual closing)
  sloganNarration: 'لِكُلِّ قِصَّةٍ رِوايَة، ⏸ وَهُنا سَتَجِدُ رِواياتٍ ⏸ شَكَّلَتْ عالَمَنا الحالِيّ.',
  tagline: 'من ظلام السؤال إلى نور المعرفة.',
  signature: 'بطريقة نَفَقْ', // optional narrative signature, only where it fits
  // the short outro of every video from EP.002 v3 (founder standards, 2026-12-16, docs/standards.md): at most 4-5 s
  // with the transition and the follow request, after a 0.4-0.7 s pause that ends the story. Visual `closing-short`,
  // narration endPhraseNarration ⏸ endFollowNarration (prep checks it). From 2026-12-21 the slogan is back in the
  // outro (founder): `closing-question` = question, logo, endSloganNarration, endFollowNarration.
  endPhrase: 'للقصّةِ عُمقٌ آخر.',
  endPhraseNarration: 'لِلْقِصَّةِ عُمْقٌ آخَر.',
  followLabel: 'تابع نَفَق', // beside the small ⊕ mark, with the handle under it
  // SUPERSEDED by the short outro above (EP.002 v1-v2 only): the merged outro (founder's fixed prompt, 2026-12-16, docs/malath-prompt.md): ONE
  // sequence: the video's own closing question, then the slogan, then ONE request (usually follow). Founder's example:
  // «فهل كانت البئر السابعة حظًا أم إصرارًا؟ لكل قصةٍ رواية، تابع نَفَقْ.» Visual `closing-follow`; its narration is
  // <question> ⏸⏸ endSloganNarration ⏸ endFollowNarration (prep checks it). The slogan is the FULL official slogan
  // (founder, 2026-12-16, after EP.002 v1 used only its first half), spoken exactly as approved in EP.001, so its
  // cached takes are reused: one cue per phrase, one screen line per phrase (endSloganLines).
  endSloganLines: ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكّلتْ عالمَنا الحالي.'],
  endSloganNarration: 'لِكُلِّ قِصَّةٍ رِوايَة، ⏸ وَهُنا سَتَجِدُ رِواياتٍ ⏸ شَكَّلَتْ عالَمَنا الحالِيّ.',
  endFollowNarration: 'تابِعْ نَفَقْ.',
  // EP.001 only (v5 closing, before the fixed prompt): same words, same interactive card. Since
  // 2026-12-16 (v5) it lives inside the one closing (visual closing): official outro + slogan, then this request
  cta: {
    narration: 'أَيُّ قِصَّةٍ تَوَدّونَ أَنْ نَرْوِيَها؟ ⏸ شارِكونا آراءَكُم في التَّعْليقات، ⏸ وَلا تَنْسَوُا الإِعْجابَ وَالاشْتِراك… ⏸ وَمُتابَعَةَ حِساباتِنا لِلمَزيد.',
    question: 'أيُّ قصةٍ تودّون أن نرويها؟',
    comment: 'تعليق',
    like: 'إعجاب',
    subscribe: 'اشتراك',
    subscribed: 'مشترك',
    follow: 'متابعة',
    followed: 'تمّت المتابعة',
    followLine: 'تابعوا حساباتنا للمزيد',
    captionAsk: 'أيُّ قصةٍ تودّون أن نرويها؟ شاركونا آراءكم في التعليقات، ولا تنسوا الإعجاب والاشتراك ومتابعة حساباتنا للمزيد.',
  },
  files: {
    logo: 'brand/nfq-identity.png', // official identity image, unmodified (also the profile picture)
    outro: 'brand/nfq-outro-1080p.mp4', // 1080p mezzanine of the official outro (picture unchanged, no audio)
    outroOriginal: 'brand/nfq-outro-v2-4k.mov',
    sonicLogo: 'brand/sound/nfq_signature.wav',
  },
  // official outro timeline (s), measured frame by frame: the 9:16 layouts and the soundtrack follow it
  outro: {dur: 6.0, fps: 24, revealAt: 3.88, completeFrom: 4.3, fadeFrom: 5.35, emblemWidth: 0.494},
  color: {
    void: '#12100E', // deep black field (26 % of the identity image)
    charcoal: '#1B1B19',
    umber: '#2F1D10', // dark earth brown
    smoke: '#332C25',
    earth: '#51331C',
    taupe: '#504439',
    bronzeDeep: '#785131',
    bronze: '#A1734B', // metallic bronze (rim, letters)
    bronzeLit: '#C58953', // lit bronze, the brand accent line
    gold: '#CFA174', // antique gold
    amber: '#E3A56A', // warm amber light
    lamp: '#EABA68', // lamp glow, headline numbers
    parchment: '#F3E5CF', // light, knowledge
  },
} as const;
