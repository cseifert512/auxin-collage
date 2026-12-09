// A camera that moves through a grown planting: the studio's own drawing (timber, plants, the ground's shade and the
// beds), one picture a frame, with the camera carried along a path of key positions while the day goes on.
//
//   node pipeline/moves.mjs <snapshot> --run=<run> --move=<move.json> --out=<folder> [--size=1080x1920]
//        [--only=0,90,180] [--from=<frame>]
//        [--passes=beauty,id,depth,normal,shade,lines [--line-scale=2]]  the picture taken apart instead, frame by
//            frame, as pipeline/passes.mjs writes it (<out>/<pass>/NNNN.png and passes.json, the ground left out), so
//            that collage/styles.py can style a moving camera
//
// move.json:
//   { "frames": 360,
//     "keys": [ { "t": 0, "eye": [x, y, z], "at": [x, y, z], "fov": 55 }, ... ],   three.js axes, y up, metres;
//                                                                                  fov from top to bottom, degrees
//     "ease": "inout" | "linear",          how time runs along the keys (default inout: a start and stop eased)
//     "days": { "from": "lastSummer" }     one day held, or { "from": "planted", "to": "lastSummer" } growing;
//                                          each end a number of days or planted, last, lastSummer
//     "dayEase": "linear" | "inout" | "out",  how the days run (default linear; out: the early years quicker, so a
//                                          time-lapse is not half bare timber while the first stems climb)
//     "wind": true,                        leaves move with the film's own clock (1/30 s a frame); false holds them
//     "place": true }                      the place drawn round the Bower (studio ?place: ground, meadow, trees, sky)
// A key may also carry "focus" (metres from the lens, written per frame into move.json for collage/styles.py's lens)
// and "sun": [day of the year, hour] (the light moved as the camera moves). "days" may instead be
//     { "summers": ["06-01", "08-31"], "hold": 60 }   only those weeks of each year from planting to the last summer,
//                                          run through one after another (no winter between), the last frames held
//
// The path passes through every key: between keys it is a cubic (Hermite) whose slope at each key is taken from the
// keys either side, so the camera does not jolt as it passes a key. Each key's t is where along the move it falls
// (0 to 1). Writes <out>/frames/NNNN.png (RGBA, the paper left clear) and <out>/move.json saying what was drawn.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { startStudio } from './headless.mjs';

const options = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => [a.slice(2).split('=')[0], a.slice(2).split('=').slice(1).join('=')]));
const [snapshot] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
if (!snapshot || !options.run || !options.move || !options.out) throw new Error('usage: node pipeline/moves.mjs <snapshot> --run=<run> --move=<move.json> --out=<folder> [--size=1080x1920]');
const move = JSON.parse(readFileSync(options.move, 'utf8'));
const [width, height] = (options.size ?? '1080x1920').split('x').map(Number);
const out = resolve(options.out);
const PORT = 5321;
const SCALE = 2;
const N = move.frames;
const keys = move.keys;
if (!(keys?.length >= 1) || keys.some((k, i) => i > 0 && k.t <= keys[i - 1].t)) throw new Error('move.json: keys must be given, their t rising');

const smooth = (u) => 0.5 - 0.5 * Math.cos(Math.PI * u);
/** Where the path is at u (0 to 1): each of eye, at and fov through its keys, as a cubic with slopes from the neighbours. */
function along(u) {
  if (keys.length === 1 || u <= keys[0].t) return keys[0];
  if (u >= keys.at(-1).t) return keys.at(-1);
  let k = 0;
  while (keys[k + 1].t < u) k++;
  const a = keys[k];
  const b = keys[k + 1];
  const h = b.t - a.t;
  const s = (u - a.t) / h;
  const slope = (i, get) => {
    const p = keys[Math.max(0, i - 1)];
    const n = keys[Math.min(keys.length - 1, i + 1)];
    return n.t === p.t ? 0 : ((get(n) - get(p)) / (n.t - p.t)) * h;
  };
  const h00 = 2 * s ** 3 - 3 * s ** 2 + 1;
  const h10 = s ** 3 - 2 * s ** 2 + s;
  const h01 = -2 * s ** 3 + 3 * s ** 2;
  const h11 = s ** 3 - s ** 2;
  const at = (get) => h00 * get(a) + h10 * slope(k, get) + h01 * get(b) + h11 * slope(k + 1, get);
  return {
    eye: [0, 1, 2].map((j) => at((q) => q.eye[j])),
    at: [0, 1, 2].map((j) => at((q) => q.at[j])),
    fov: at((q) => q.fov ?? 55),
    focus: keys.some((q) => q.focus !== undefined) ? at((q) => q.focus ?? 10) : undefined,
    sun: keys.some((q) => q.sun) ? [0, 1].map((j) => at((q) => (q.sun ?? keys.find((w) => w.sun).sun)[j])) : undefined,
  };
}

const kinds = options.passes ? options.passes.split(',') : null;
const lineScale = Number(options['line-scale'] ?? 2);
for (const k of kinds ?? ['frames']) mkdirSync(resolve(out, k), { recursive: true });
const studio = await startStudio(PORT, snapshot);
try {
  const k0 = keys[0];
  const query = { plate: '', run: options.run, timber: move.timber ?? 'wood', eye: k0.eye.join(','), at: k0.at.join(','), fov: String(k0.fov ?? 55), build: '1', ...(kinds ? { passes: '', ...(move.place ? {} : { ground: '0' }) } : {}), ...(move.place ? { place: '' } : {}) };
  const page = await studio.open(query, { width: width / SCALE, height: height / SCALE, scale: SCALE });
  const size = await page.js('[window.studio.paper.renderer.domElement.width, window.studio.paper.renderer.domElement.height]');
  if (size[0] !== width || size[1] !== height) throw new Error(`the canvas is ${size.join(' x ')}, not ${width} x ${height}`);
  const run = await page.js('window.studio.state().run');
  if (run !== options.run) throw new Error(`the studio has no run "${options.run}" for ${snapshot} (it opened ${run}): npm run grow`);
  const line = await page.js('window.studio.line()');
  const day = (v) => (typeof v === 'number' ? v : { planted: line.planted, last: line.last, lastSummer: line.lastSummer }[v ?? 'lastSummer']);
  const d0 = day(move.days?.from);
  const d1 = move.days?.to === undefined ? d0 : day(move.days.to);
  // only the summers: each year's window from planting to the last summer, laid end to end
  let summer = null;
  if (move.days?.summers) {
    const probe = await page.js("window.studio.moment('date:2000-01-01')");
    const startMs = Date.parse('2000-01-01T00:00:00Z') - probe * 86_400_000;
    const asDay = (y, md) => (Date.parse(`${y}-${md}T00:00:00Z`) - startMs) / 86_400_000;
    const windows = [];
    for (let y = new Date(startMs + line.planted * 86_400_000).getUTCFullYear(); asDay(y, move.days.summers[0]) <= line.lastSummer; y++) {
      const a = Math.max(line.planted, asDay(y, move.days.summers[0]));
      const b = Math.min(line.lastSummer, asDay(y, move.days.summers[1]));
      if (b > a) windows.push([a, b]);
    }
    const total = windows.reduce((t, [a, b]) => t + b - a, 0);
    const hold = move.days.hold ?? 0;
    summer = (i) => {
      let left = Math.min(1, i / Math.max(1, N - 1 - hold)) * total;
      for (const [a, b] of windows) {
        if (left <= b - a) return a + left;
        left -= b - a;
      }
      return windows.at(-1)[1];
    };
  }
  const only = options.only ? new Set(options.only.split(',').map(Number)) : null;
  const first = Number(options.from ?? 0);
  const wind = move.wind !== false ? 1 / 30 : 0;
  const save = (file, dataUrl) => writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64'));
  const began = performance.now();
  const frames = [];
  let drawn = 0;
  for (let i = 0; i < N; i++) {
    const f = N === 1 ? 0 : i / (N - 1);
    const p = along(move.ease === 'linear' ? f : smooth(f));
    const d = summer ? summer(i) : d0 + (move.dayEase === 'inout' ? smooth(f) : move.dayEase === 'out' ? 1 - (1 - f) ** 2 : f) * (d1 - d0);
    frames.push({ file: `${String(i).padStart(4, '0')}.png`, day: Number(d.toFixed(2)), eye: p.eye.map((v) => Number(v.toFixed(3))), at: p.at.map((v) => Number(v.toFixed(3))), fov: Number(p.fov.toFixed(2)), ...(p.focus !== undefined ? { focus: Number(p.focus.toFixed(3)) } : {}), ...(p.sun ? { sun: p.sun.map((v) => Number(v.toFixed(3))) } : {}) });
    if ((only && !only.has(i)) || i < first) continue;
    if (p.sun) await page.js(`window.studio.sun(${p.sun[0]}, ${p.sun[1]})`);
    await page.js(`window.studio.paper.fix(${JSON.stringify(p.eye)}, ${JSON.stringify(p.at)}, ${p.fov})`);
    // drawn twice, as frames.mjs does, so that leaves and shade are brought up to the day; the clock moves once
    await page.js(`window.studio.film(${d}, ${wind})`);
    await page.js(`window.studio.paper.fix(${JSON.stringify(p.eye)}, ${JSON.stringify(p.at)}, ${p.fov})`);
    await page.js(`window.studio.film(${d}, 0)`);
    if (page.problems.length) throw new Error(`the studio failed:\n  ${page.problems.join('\n  ')}`);
    if (!kinds) save(resolve(out, 'frames', frames[i].file), await page.js(`window.studio.paper.renderer.domElement.toDataURL('image/png')`));
    else
      for (const k of kinds) {
        if (k === 'beauty') {
          await page.js('window.studio.paper.render()');
          save(resolve(out, k, frames[i].file), await page.js(`window.studio.paper.renderer.domElement.toDataURL('image/png')`));
        } else save(resolve(out, k, frames[i].file), await page.js(`window.studio.passes.take(${JSON.stringify(k)}, ${lineScale})`));
      }
    drawn++;
    if (drawn === 1 || i % 30 === 0 || i === N - 1) console.log(`  frame ${i} of ${N}, day ${d.toFixed(0)}, ${((performance.now() - began) / 1000 / drawn).toFixed(2)} s a frame`);
  }
  if (kinds) {
    const legend = await page.js('window.studio.passes.legend()');
    const camera = await page.js('(() => { const c = window.studio.paper.camera(); return { near: c.near, far: c.far, fovDeg: c.fov, aspect: c.aspect }; })()');
    const made = frames.filter((f, i) => (!only || only.has(i)) && i >= first).map((f) => ({ file: f.file, day: f.day, bare: false, eye: f.eye, at: f.at, fov: f.fov }));
    writeFileSync(resolve(out, 'passes.json'), `${JSON.stringify({ source: { snapshot, run: options.run, timber: move.timber ?? 'wood', move: options.move }, width, height, stroke: 1, lineScale, passes: kinds, camera: { eye: keys[0].eye, at: keys[0].at, fovDeg: keys[0].fov ?? 55, axes: 'three.js, y up', moving: true, ...camera }, legend, frames: made }, null, 2)}
`);
  }
  writeFileSync(resolve(out, 'move.json'), `${JSON.stringify({ snapshot, run: options.run, width, height, fps: 30, axes: 'three.js, y up', move, frames }, null, 1)}\n`);
  page.close();
  console.log(`written: ${drawn} frames in ${out}, ${((performance.now() - began) / 60000).toFixed(1)} min`);
} finally {
  studio.stop();
}
process.exit(0);
