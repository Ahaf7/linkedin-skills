// نَفَقْ | NFQ brand configuration: the single source every template reads the channel identity from
// (name, slogan, palette, logo, outro, sonic logo). Adopted 2026-12-15 from the founder's official identity image
// and official outro. Palette measured on the identity image (k-means, docs/brand.md). The media files are
// git-ignored (public repo) and rebuilt by tools/brandkit.py from the two untouched originals.
export const BRAND = {
  name: {ar: 'نَفَقْ', arPlain: 'نفق', en: 'NFQ', full: 'نَفَقْ | NFQ'},
  slogan: 'لكلِّ قصةٍ رواية، وهنا ستجدُ رواياتٍ شكّلتْ عالمَنا الحالي.',
  sloganLines: ['لكلِّ قصةٍ رواية،', 'وهنا ستجدُ رواياتٍ', 'شكّلتْ عالمَنا الحالي.'],
  tagline: 'من ظلام السؤال إلى نور المعرفة.',
  signature: 'بطريقة نَفَقْ', // optional narrative signature, only where it fits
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
