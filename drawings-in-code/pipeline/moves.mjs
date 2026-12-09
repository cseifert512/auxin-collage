// A camera that moves through a grown planting: the studio's own drawing (timber, plants, the ground's shade and the
// beds), one picture a frame, with the camera carried along a path of key positions while the day goes on.
//
//   node pipeline/moves.mjs <snapshot> --run=<run> --move=<move.json> --out=<folder> [--size=1080x1920]
//        [--only=0,90,180] [--from=<frame>] [--to=<frame, not drawn>] [--place=meadow|water|clouds]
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
// A film that loops gives "loop" instead of "keys": { "centre": [x, y, z], "radius": 15, "height": 1.6, "angleDeg": 40,
// "swingDeg": 7, "radiusSwing": 0.6, "heightSwing": 0.2, "fov": 52, "focus": 14 }, a slow sway round the centre
// whose last frame runs on into its first. "place" may name a place: true or "meadow", "water", "clouds".
//
// A film of the building going together gives "beats" ({ "grid": <beat grid json, from this file>, "start": <beat> })
// and "phases": [{ "fromBeat": 1, "show": "grown" }, { "fromBeat": 5, "show": "build", "schedule": [[beat, count,
// {frames, drop}], ...] }, { "fromBeat": 21, "show": "grow", "days": { "summers": ["06-01", "08-31"] } },
// { "fromBeat": 31, "show": "grown" }]. In "build" the members come in the order assembly.json gives, each
// schedule entry landing `count` of them on its beat (fractions for half and quarter beats): each comes down (arches,
// hoops, rings, the crown) or slides in along its own length, eases, touches its seat on the beat, dips a few
// centimetres past it and settles. Every touch is written to <out>/arrivals.json (frame, time, beat, members).
//
// The path passes through every key: between keys it is a cubic (Hermite) whose slope at each key is taken from the
// keys either side, so the camera does not jolt as it passes a key. Each key's t is where along the move it falls
// (0 to 1). Writes <out>/frames/NNNN.png (RGBA, the paper left clear) and <out>/move.json saying what was drawn.
import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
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
const loop = move.loop;
const keys = move.keys ?? (loop ? [{ t: 0, eye: [0, loop.height, loop.radius], at: loop.centre, fov: loop.fov }] : null);
if (!(keys?.length >= 1) || keys.some((k, i) => i > 0 && k.t <= keys[i - 1].t)) throw new Error('move.json: keys must be given, their t rising');
/** The looping sway at frame i of N: back where it began at frame N. */
function swayAt(i) {
  const a = (2 * Math.PI * i) / N;
  const turn = THREE_DEG * (loop.angleDeg + (loop.swingDeg ?? 6) * Math.sin(a));
  const r = loop.radius + (loop.radiusSwing ?? 0) * Math.cos(a);
  const y = loop.height + (loop.heightSwing ?? 0) * Math.sin(2 * a);
  return { eye: [loop.centre[0] + r * Math.sin(turn), y, loop.centre[2] + r * Math.cos(turn)], at: loop.centre, fov: loop.fov ?? 52, focus: loop.focus, ...(loop.sun ? { sun: loop.sun } : {}) };
}
const THREE_DEG = Math.PI / 180;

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
  if (options.place !== undefined) move.place = options.place || true;
  const query = { plate: '', run: options.run, timber: move.timber ?? 'wood', eye: k0.eye.join(','), at: k0.at.join(','), fov: String(k0.fov ?? 55), build: '1', ...(kinds ? { passes: '', ...(move.place ? {} : { ground: '0' }) } : {}), ...(move.place ? { place: typeof move.place === 'string' ? move.place : '' } : {}) };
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
  const summersAsked = move.days?.summers ?? move.phases?.find((ph) => ph.show === 'grow')?.days?.summers;
  let summerU = null;
  if (summersAsked) {
    const probe = await page.js("window.studio.moment('date:2000-01-01')");
    const startMs = Date.parse('2000-01-01T00:00:00Z') - probe * 86_400_000;
    const asDay = (y, md) => (Date.parse(`${y}-${md}T00:00:00Z`) - startMs) / 86_400_000;
    const windows = [];
    for (let y = new Date(startMs + line.planted * 86_400_000).getUTCFullYear(); asDay(y, summersAsked[0]) <= line.lastSummer; y++) {
      const a = Math.max(line.planted, asDay(y, summersAsked[0]));
      const b = Math.min(line.lastSummer, asDay(y, summersAsked[1]));
      if (b > a) windows.push([a, b]);
    }
    const total = windows.reduce((t, [a, b]) => t + b - a, 0);
    const hold = move.days?.hold ?? 0;
    summerU = (u) => {
      let left = Math.min(1, Math.max(0, u)) * total;
      for (const [a, b] of windows) {
        if (left <= b - a) return a + left;
        left -= b - a;
      }
      return windows.at(-1)[1];
    };
    if (move.days?.summers) summer = (i) => summerU(i / Math.max(1, N - 1 - hold));
    else summer = null;
  }
  // ---- a film of the building going together, timed to a song's beats ----
  let phaseAt = null;
  let offsetsAt = null;
  const arrivals = [];
  if (move.phases) {
    const grid = Object.values(JSON.parse(readFileSync(resolve(dirname(resolve(options.move)), move.beats.grid), 'utf8')))[0].beats;
    const t0 = grid[move.beats.start];
    /** The frame (fractional) of beat b, counted from 1 at the film's first frame; fractions between grid beats. */
    const beatFrame = (b) => {
      const x = move.beats.start + (b - 1);
      const i = Math.floor(x);
      return (grid[i] + (grid[i + 1] - grid[i]) * (x - i) - t0) * 30;
    };
    const phases = move.phases.map((ph) => ({ ...ph, from: beatFrame(ph.fromBeat) }));
    const members = await page.js('window.studio.members()');
    const build = phases.find((ph) => ph.show === 'build');
    const landings = [];
    // a landing names its members (ids, in the order they touch), or a count taken in turn from the building's order
    const index = new Map(members.map((m, k) => [m.id, k]));
    let next = 0;
    for (const [beat, what, extra] of build.schedule) {
      const ms = Array.isArray(what) ? what.map((id) => { if (!index.has(id)) throw new Error(`move.json: no member ${id}`); return index.get(id); }) : Array.from({ length: what }, (_, k) => next + k);
      if (!Array.isArray(what)) next += what;
      landings.push({ beat, frame: beatFrame(beat), members: ms, extra: extra ?? {} });
    }
    const landed = landings.flatMap((l) => l.members);
    if (landed.length !== members.length || new Set(landed).size !== members.length) throw new Error(`move.json: the schedule lands ${landed.length} members (${new Set(landed).size} different), the building has ${members.length}`);
    landings.forEach((l, j) => {
      const gap = j ? l.frame - landings[j - 1].frame : 18;
      l.dur = l.extra.frames ?? Math.max(6, Math.min(16, gap * 1.4));
    });
    // each member's way in: down from above for the big pieces, along its own length for the rest
    const DOWN = { arch: 2.4, hoop: 1.9, ring: 2.0, crown: 3.0 };
    const way = members.map((m) => {
      if (DOWN[m.family]) return [0, DOWN[m.family], 0];
      const a = m.line[0];
      const b = m.line.at(-1);
      const len = Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]) || 1;
      const d = Math.min(1.4, 0.35 * m.lengthM + 0.4);
      return [((a[0] - b[0]) / len) * d, ((a[1] - b[1]) / len) * d + 0.25, ((a[2] - b[2]) / len) * d];
    });
    const timing = new Array(members.length);
    // a landing of several may ripple along them, each touching its seat stagger frames after the one before
    for (const l of landings) l.members.forEach((m, k) => (timing[m] = { touch: l.frame + k * (l.extra.stagger ?? 0), dur: l.dur, drop: l.extra.drop ?? 1 }));
    // touches its seat halfway through, dips a little past it, settles: s = 1 + 2(t-1)^3 + (t-1)^2
    const ease = (t) => 1 + 2 * (t - 1) ** 3 + (t - 1) ** 2;
    offsetsAt = (i) =>
      timing.map(({ touch, dur, drop }, m) => {
        const t = (i - (touch - dur / 2)) / dur;
        if (t < 0) return null;
        const k = 1 - ease(Math.min(1, t));
        return way[m].map((v) => Number((v * drop * k).toFixed(4)));
      });
    const buildEnd = Math.ceil(Math.max(...timing.map((t) => t.touch + t.dur / 2))) + 1;
    for (const l of landings)
      arrivals.push({ frame: Math.round(l.frame), ...(l.extra.stagger ? { lastFrame: Math.round(l.frame + (l.members.length - 1) * l.extra.stagger) } : {}), time: Number((l.frame / 30).toFixed(3)), beat: l.beat, members: l.members.map((m) => members[m].id), family: [...new Set(l.members.map((m) => members[m].family))].join('+'), count: l.members.length, lengthM: Number(l.members.reduce((t, m) => t + members[m].lengthM, 0).toFixed(2)) });
    const grow = phases.find((ph) => ph.show === 'grow');
    const growEnd = phases.find((ph) => ph.from > grow.from)?.from ?? N;
    phaseAt = (i) => {
      const ph = [...phases].reverse().find((q) => i >= Math.round(q.from));
      if (ph.show === 'build' || (ph.show === 'grow' && i < buildEnd)) return { show: 'build' };
      if (ph.show === 'grow') return { show: 'grow', u: Math.min(1, (i - buildEnd) / Math.max(1, growEnd - buildEnd)) };
      return { show: 'grown' };
    };
  }
  const only = options.only ? new Set(options.only.split(',').map(Number)) : null;
  const first = Number(options.from ?? 0);
  const end = Number(options.to ?? Infinity);
  const wind = move.wind !== false ? 1 / 30 : 0;
  const save = (file, dataUrl) => writeFileSync(file, Buffer.from(dataUrl.slice(dataUrl.indexOf(',') + 1), 'base64'));
  const began = performance.now();
  const frames = [];
  let drawn = 0;
  for (let i = 0; i < N; i++) {
    const f = N === 1 ? 0 : i / (N - 1);
    const p = loop ? swayAt(i) : along(move.ease === 'linear' ? f : smooth(f));
    const phase = phaseAt ? phaseAt(i) : null;
    let d = summer ? summer(i) : d0 + (move.dayEase === 'inout' ? smooth(f) : move.dayEase === 'out' ? 1 - (1 - f) ** 2 : f) * (d1 - d0);
    frames.push({ file: `${String(i).padStart(4, '0')}.png`, day: Number(d.toFixed(2)), eye: p.eye.map((v) => Number(v.toFixed(3))), at: p.at.map((v) => Number(v.toFixed(3))), fov: Number(p.fov.toFixed(2)), ...(p.focus !== undefined ? { focus: Number(p.focus.toFixed(3)) } : {}), ...(p.sun ? { sun: p.sun.map((v) => Number(v.toFixed(3))) } : {}) });
    if (phase?.show === 'grown') d = line.lastSummer;
    // the plants grow quick at first and settle
    if (phase?.show === 'grow') d = summerU(1 - (1 - phase.u) ** 2);
    // before the plants go in: any moment of the build, the members posed by this film
    if (phase?.show === 'build') d = line.planted - 0.5;
    frames[i].day = Number(d.toFixed(2));
    frames[i].phase = phase?.show;
    if ((only && !only.has(i)) || i < first || i >= end) continue;
    if (phase) await page.js(`window.studio.pose(${phase.show === 'build' ? JSON.stringify(offsetsAt(i)) : 'null'})`);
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
    const made = frames.filter((f, i) => (!only || only.has(i)) && i >= first && i < end).map((f) => ({ file: f.file, day: f.day, bare: false, eye: f.eye, at: f.at, fov: f.fov }));
    writeFileSync(resolve(out, 'passes.json'), `${JSON.stringify({ source: { snapshot, run: options.run, timber: move.timber ?? 'wood', move: options.move }, width, height, stroke: 1, lineScale, passes: kinds, camera: { eye: keys[0].eye, at: keys[0].at, fovDeg: keys[0].fov ?? 55, axes: 'three.js, y up', moving: true, ...camera }, legend, frames: made }, null, 2)}
`);
  }
  if (arrivals.length) writeFileSync(resolve(out, 'arrivals.json'), `${JSON.stringify({ about: 'each landing of timber on its seat: the frame and time it touches (30 fps), the beat of the song (1 = the first frame), the members, their family, how many, their length together in metres', fps: 30, arrivals }, null, 1)}\n`);
  writeFileSync(resolve(out, 'move.json'), `${JSON.stringify({ snapshot, run: options.run, width, height, fps: 30, axes: 'three.js, y up', move, frames }, null, 1)}\n`);
  page.close();
  console.log(`written: ${drawn} frames in ${out}, ${((performance.now() - began) / 60000).toFixed(1)} min`);
} finally {
  studio.stop();
}
process.exit(0);
