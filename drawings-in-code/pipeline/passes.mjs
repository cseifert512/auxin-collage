// Passes of a picture from a fixed camera, for styling it elsewhere (collage/styles.py): for each frame, the picture
// itself and the same picture taken apart (studio/src/passes.ts says what each pass holds).
//
// A grown planting on a snapshot, frame for frame as pipeline/frames.mjs draws it:
//   node pipeline/passes.mjs <snapshot> --run=<run> --eye=17,3.4,19 --at=0,2.6,0 --fov=34 [--size=2400x1600]
//        [--days=<frames.json or list of days>] [--only=0,51,96] [--frames=150] [--to-the-end] [--stroke=2]
//        [--timber=wood|bare|ink] [--passes=beauty,id,depth,normal,shade,lines] [--line-scale=2] --out=<folder>
// Any building as a .glb (in this repository), drawn under the studio's light with its own materials:
//   node pipeline/passes.mjs --glb=<file.glb> --eye=x,y,z --at=x,y,z [--fov=34] [--size=2400x1600] --out=<folder>
//        [--shift=x,y]  a Blender lens shift (fractions of the larger side), for a level camera on a tall building
//        [--hide=<node>,...]  nodes left out, such as the plants, to draw a building bare
//
// Writes <out>/<pass>/NNNN.png for each pass and frame (a .glb is one frame, 0000), and passes.json saying what
// was drawn, how to read each pass, and what each category and material number in the id pass is.
// --days takes a frames.json written by frames.mjs (or by the collage's rising set): its frames' days, and frame 0
// drawn bare when it says so, so the passes register with those frames exactly. --only keeps some of its frames.
// The camera is named as frames.mjs names it (three.js axes, y up; fov from top to bottom).
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { startStudio } from './headless.mjs';

const options = Object.fromEntries(process.argv.slice(2).filter((a) => a.startsWith('--')).map((a) => [a.slice(2).split('=')[0], a.slice(2).split('=').slice(1).join('=')]));
const [snapshot] = process.argv.slice(2).filter((a) => !a.startsWith('--'));
const glb = options.glb ? resolve(options.glb) : null;
if ((!snapshot && !glb) || (snapshot && !options.run) || !options.eye || !options.at || !options.out) {
  throw new Error('usage: node pipeline/passes.mjs <snapshot> --run=<run> --eye=x,y,z --at=x,y,z --out=<folder> [--days=frames.json] [--only=0,51]\n   or: node pipeline/passes.mjs --glb=<file> --eye=x,y,z --at=x,y,z --out=<folder>');
}
if (glb && !existsSync(glb)) throw new Error(`no such .glb: ${glb}`);
const [width, height] = (options.size ?? '2400x1600').split('x').map(Number);
const out = resolve(options.out);
const kinds = (options.passes ?? 'beauty,id,depth,normal,shade,lines').split(',');
const lineScale = Number(options['line-scale'] ?? 2);
const PORT = 5319;
const SCALE = 2;

// which moments: from a frames.json, a list of days, or evenly spaced as frames.mjs spaces them
let moments = null;
if (options.days) {
  const read = JSON.parse(readFileSync(options.days, 'utf8'));
  const list = Array.isArray(read) ? read : read.frames;
  moments = list.map((f, i) => (typeof f === 'number' ? { i, day: f, bare: false } : { i, day: f.day, bare: !!f.bare }));
}
const only = options.only ? new Set(options.only.split(',').map(Number)) : null;

mkdirSync(out, { recursive: true });
for (const k of kinds) mkdirSync(resolve(out, k), { recursive: true });
const studio = await startStudio(PORT, glb ? null : snapshot);
try {
  const stroke = options.stroke ? { stroke: options.stroke } : {};
  const query = glb
    ? { plate: '', ground: '0', glb: glb.replaceAll('\\', '/'), eye: options.eye, at: options.at, fov: options.fov ?? '34', ...stroke, ...(options.shift ? { shift: options.shift } : {}), ...(options.hide ? { hide: options.hide } : {}) }
    : { plate: '', passes: '', ground: '0', run: options.run, timber: options.timber ?? 'wood', eye: options.eye, at: options.at, fov: options.fov ?? '34', build: '1', ...stroke };
  const page = await studio.open(query, { width: width / SCALE, height: height / SCALE, scale: SCALE, page: glb ? 'glb.html' : '' });
  const size = await page.js('[window.studio.paper.renderer.domElement.width, window.studio.paper.renderer.domElement.height]');
  if (size[0] !== width || size[1] !== height) throw new Error(`the canvas is ${size.join(' x ')}, not ${width} x ${height}`);
  const save = (file, dataUrl) => writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64'));
  const done = [];
  if (!glb) {
    const run = await page.js('window.studio.state().run');
    if (run !== options.run) throw new Error(`the studio has no run "${options.run}" for ${snapshot} (it opened ${run}): npm run grow`);
    const line = await page.js('window.studio.line()');
    if (!moments) {
      const count = Number(options.frames ?? 150);
      const end = 'to-the-end' in options ? line.last : line.lastSummer;
      moments = Array.from({ length: count + 1 }, (_, i) => ({ i, day: i === 0 ? line.planted : line.planted + ((i - 1) / Math.max(1, count - 1)) * (end - line.planted), bare: i === 0 }));
    }
  } else moments = [{ i: 0, day: null, bare: false }];
  const began = performance.now();
  const todo = moments.filter((m) => !only || only.has(m.i));
  for (const [n, m] of todo.entries()) {
    const name = `${String(m.i).padStart(4, '0')}.png`;
    if (glb) await page.js('window.studio.render()');
    else {
      // drawn twice, as frames.mjs does, so that leaves and shade are brought up to the day
      await page.js(`window.studio.film(${m.day}, 0, undefined, ${m.bare})`);
      await page.js(`window.studio.film(${m.day}, 0, undefined, ${m.bare})`);
    }
    if (page.problems.length) throw new Error(`the studio failed:\n  ${page.problems.join('\n  ')}`);
    for (const k of kinds) {
      if (k === 'beauty') {
        // the picture as drawn: put back after any pass drawn into the canvas before it
        await page.js(glb ? 'window.studio.render()' : 'window.studio.paper.render()');
        save(resolve(out, k, name), await page.js(`window.studio.paper.renderer.domElement.toDataURL('image/png')`));
      } else save(resolve(out, k, name), await page.js(`window.studio.passes.take(${JSON.stringify(k)}, ${lineScale})`));
    }
    done.push({ file: name, day: m.day, bare: m.bare });
    console.log(`  ${n + 1} of ${todo.length}: frame ${m.i}${m.day === null ? '' : `, day ${Number(m.day).toFixed(1)}`}, ${((performance.now() - began) / 1000 / (n + 1)).toFixed(1)} s a frame`);
  }
  const legend = await page.js('window.studio.passes.legend()');
  const camera = await page.js('(() => { const c = window.studio.paper.camera(); return { near: c.near, far: c.far, fovDeg: c.fov, aspect: c.aspect }; })()');
  const previous = existsSync(resolve(out, 'passes.json')) ? JSON.parse(readFileSync(resolve(out, 'passes.json'), 'utf8')) : null;
  const frames = [...new Map([...(previous?.frames ?? []), ...done].map((f) => [f.file, f])).values()].sort((a, b) => a.file.localeCompare(b.file));
  writeFileSync(
    resolve(out, 'passes.json'),
    `${JSON.stringify({ source: glb ? { glb } : { snapshot, run: options.run, timber: options.timber ?? 'wood' }, width, height, stroke: Number(options.stroke ?? 1), lineScale, passes: kinds, camera: { eye: options.eye.split(',').map(Number), at: options.at.split(',').map(Number), fovDeg: Number(options.fov ?? 34), axes: 'three.js, y up', ...camera }, legend, frames }, null, 2)}\n`,
  );
  page.close();
  console.log(`written: ${done.length} frames of ${kinds.join(', ')} in ${out}, ${((performance.now() - began) / 60000).toFixed(1)} min`);
} finally {
  studio.stop();
}
process.exit(0);
