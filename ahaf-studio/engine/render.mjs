// Renders a job written by tools/ahaf.py: bundle once, then each changed scene, the cover, or review stills.
// Usage: node render.mjs <job.json>
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import {bundle} from '@remotion/bundler';
import {renderMedia, renderStill, selectComposition} from '@remotion/renderer';

const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const browserExecutable = process.env.AHAF_CHROME
  || ['/opt/pw-browsers/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell']
    .find((p) => fs.existsSync(p));

const t0 = Date.now();
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), rootDir: process.cwd(), publicDir: path.resolve('public')});
// The bundle copies public/ (~1.5 GB) into the temp dir and Remotion never removes it: 96 of them filled the disk
// (EP.004). Remove it on every exit, a crash included.
const dropBundle = () => { try { fs.rmSync(serveUrl, {recursive: true, force: true}); } catch {} };
process.on('exit', dropBundle);
for (const sig of ['SIGINT', 'SIGTERM']) process.on(sig, () => process.exit(130));
const common = {serveUrl, browserExecutable, chromiumOptions: {gl: 'swangle'}, logLevel: 'error', timeoutInMilliseconds: 120000};

for (const it of job.items) {
  const t = Date.now();
  if (it.kind === 'cover') {
    const inputProps = {slug: job.slug, ...(it.props ?? {})};
    const composition = await selectComposition({...common, id: 'Cover', inputProps});
    await renderStill({...common, composition, inputProps, output: it.out, scale: job.scale ?? 1});
  } else if (it.kind === 'still') {
    // review frame of any composition (Scene, Sheet, Cover) at a given frame
    const composition = await selectComposition({...common, id: it.comp, inputProps: it.props});
    await renderStill({...common, composition, inputProps: it.props, output: it.out, frame: it.frame ?? 0, scale: it.scale ?? 0.5});
  } else {
    const inputProps = {slug: job.slug, sceneId: it.id};
    const composition = await selectComposition({...common, id: 'Scene', inputProps});
    await renderMedia({
      ...common, composition, inputProps, codec: 'h264', outputLocation: it.out, muted: true,
      scale: job.scale, crf: job.crf, x264Preset: job.preset, pixelFormat: 'yuv420p',
      imageFormat: 'jpeg', jpegQuality: 92, concurrency: Math.max(1, os.cpus().length - 1),
    });
    fs.writeFileSync(it.keyFile, it.key);
  }
  console.log(`  ${it.id ?? it.kind} ${((Date.now() - t) / 1000).toFixed(1)}s`);
}
console.log(`render.mjs done in ${((Date.now() - t0) / 1000).toFixed(1)}s`);
