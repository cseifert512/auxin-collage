// A run of pictures from one camera that does not move, for laying over another picture: the timber standing bare,
// then the plants growing on it, each frame a lossless PNG on a clear ground.
//   node pipeline/frames.mjs <snapshot> --run=place-10y --eye=17,3.4,19 --at=0,2.6,0 --fov=34 [--size=2400x1600]
//                            [--frames=150] [--timber=wood|bare|ink] [--to-the-end] [--out=<folder>] [--measure]
// Writes <out>/0000.png (the timber alone, standing, nothing planted) and 0001.png ... (from the day of planting to
// the last midsummer of the run, or its last day with --to-the-end, evenly spaced in days), and frames.json beside
// them saying what was drawn. <out> is exports/<snapshot>-<run>-frames/ unless given.
// --measure also draws each moment again without its plants and counts the pixels that differ (`cover` in
// frames.json): how much of the picture the plants take, with the timber's own ageing left out of the count.
// --days=<file.json>, a list of days of growth, takes those moments in place of evenly spaced ones.
// --stroke=2 draws lines twice as many pixels wide: for a picture at twice the size of another of the same view.
//
// The camera is named as a three.js page names its own (eye, point looked at, field of view from top to bottom, in
// three.js axes with y up), so a picture of the same snapshot made on such a page (collage/still.html) can be
// matched pixel for pixel. Nothing is drawn but the timber, its training lines and the plants: no ground, no shade on
// the ground, no beds, no sky, no words (the studio's ?plate&ground=0). Shade the timber and plants cast on each
// other is kept.
import { mkdirSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { root, startStudio } from './headless.mjs';

const options = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => [a.slice(2).split('=')[0], a.slice(2).split('=').slice(1).join('=')]));
const [snapshot] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
if (!snapshot || !options.run || !options.eye || !options.at) throw new Error('usage: node pipeline/frames.mjs <snapshot> --run=<run> --eye=x,y,z --at=x,y,z [--fov=34] [--size=2400x1600] [--frames=150]');
const [width, height] = (options.size ?? '2400x1600').split('x').map(Number);
const asked = options.days ? JSON.parse(readFileSync(options.days, 'utf8')).map(Number) : null;
const count = asked ? asked.length : Number(options.frames ?? 150);
const timber = options.timber ?? 'wood';
const out = resolve(options.out ?? resolve(root, 'exports', `${snapshot}-${options.run}-frames`));
const PORT = 5317;
// the page is laid out at half size and drawn at twice that, as the films are
const SCALE = 2;

rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
const studio = await startStudio(PORT, snapshot);
try {
  const query = { plate: '', ground: '0', run: options.run, timber, eye: options.eye, at: options.at, fov: options.fov ?? '34', build: '1', ...(options.stroke ? { stroke: options.stroke } : {}) };
  const page = await studio.open(query, { width: width / SCALE, height: height / SCALE, scale: SCALE });
  const run = await page.js('window.studio.state().run');
  if (run !== options.run) throw new Error(`the studio has no run "${options.run}" for ${snapshot} (it opened ${run}): npm run grow`);
  const line = await page.js('window.studio.line()');
  const end = 'to-the-end' in options ? line.last : line.lastSummer;
  /** The canvas itself, read back as PNG: exactly its own pixels, with its clear ground kept as alpha. */
  const grab = async (file) => {
    const url = await page.js(`window.studio.paper.renderer.domElement.toDataURL('image/png')`);
    writeFileSync(resolve(out, file), Buffer.from(url.slice(url.indexOf(',') + 1), 'base64'));
  };
  const size = await page.js('[window.studio.paper.renderer.domElement.width, window.studio.paper.renderer.domElement.height]');
  if (size[0] !== width || size[1] !== height) throw new Error(`the canvas is ${size.join(' x ')}, not ${width} x ${height}`);
  const days = [];
  const covers = [];
  // the picture's pixels, read through a 2D canvas, and how many differ between two of them
  await page.js(`window.__pixels = () => { const c = window.studio.paper.renderer.domElement; const k = window.__k ??= Object.assign(document.createElement('canvas'), { width: c.width, height: c.height }); const g = k.getContext('2d', { willReadFrequently: true }); g.clearRect(0, 0, k.width, k.height); g.drawImage(c, 0, 0); return g.getImageData(0, 0, k.width, k.height).data; };
    window.__differ = (a, b) => { let n = 0; for (let j = 0; j < a.length; j += 4) if (Math.abs(a[j] - b[j]) > 24 || Math.abs(a[j + 1] - b[j + 1]) > 24 || Math.abs(a[j + 2] - b[j + 2]) > 24 || Math.abs(a[j + 3] - b[j + 3]) > 24) n++; return n; }; true`);
  const began = performance.now();
  for (let i = 0; i <= count; i++) {
    // frame 0: the timber standing, bare; then the day of planting to the end, evenly spaced
    const at = i === 0 ? line.planted : asked ? asked[i - 1] : line.planted + ((i - 1) / Math.max(1, count - 1)) * (end - line.planted);
    // each frame drawn twice, so that leaves and shade are brought up to the day before it is taken
    await page.js(`window.studio.film(${at}, 0, undefined, ${i === 0})`);
    await page.js(`window.studio.film(${at}, 0, undefined, ${i === 0})`);
    if (page.problems.length) throw new Error(`the studio failed:\n  ${page.problems.join('\n  ')}`);
    await grab(`${String(i).padStart(4, '0')}.png`);
    days.push(Number(at.toFixed(3)));
    if ('measure' in options) {
      if (i === 0) covers.push(0);
      else {
        await page.js('window.__full = window.__pixels(); true');
        await page.js(`window.studio.film(${at}, 0, undefined, true)`);
        await page.js(`window.studio.film(${at}, 0, undefined, true)`);
        covers.push(await page.js('window.__differ(window.__full, window.__pixels())'));
      }
    }
    if (i % 25 === 0) console.log(`  ${i} of ${count}: day ${at.toFixed(1)}, ${((performance.now() - began) / 1000 / (i + 1)).toFixed(1)} s a frame`);
  }
  const growth = await page.js('({ start: window.studio.growth.start, plants: window.studio.growth.plants.length })');
  writeFileSync(
    resolve(out, 'frames.json'),
    `${JSON.stringify({ snapshot, run: options.run, timber, width, height, stroke: Number(options.stroke ?? 1), camera: { eye: options.eye.split(',').map(Number), at: options.at.split(',').map(Number), fovDeg: Number(options.fov ?? 34), axes: 'three.js, y up' }, background: 'alpha', growthStart: growth.start, plants: growth.plants, line, frames: days.map((day, i) => ({ file: `${String(i).padStart(4, '0')}.png`, day, bare: i === 0, ...(covers.length ? { cover: covers[i] } : {}) })) }, null, 2)}\n`,
  );
  page.close();
  console.log(`written: ${count + 1} frames in ${out}, ${((performance.now() - began) / 60000).toFixed(1)} min`);
} finally {
  studio.stop();
}
process.exit(0);
