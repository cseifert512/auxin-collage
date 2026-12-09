// Grown planting -> one .glb per day, for photoreal renders of the Bower in Blender.
//
//   node collage/cine/export_growth.mjs [--days=136,858,1951,3415] [--growth=<growth.json>] [--out=<dir>]
//   node collage/cine/export_growth.mjs --reveal[=3415]   one file for an animation (revealExport)
//
// Nothing here decides what a plant looks like on a day. The simulator's own viewer is read in place
// (Horti-code-ture/packages/viewer/src/plant/view.ts, PlantView, the class the drawing studio draws with) and
// built headless, exactly as drawings-in-code/studio/src/main.ts builds it for a plate: the whole record, the
// looks of every taxon, and the timber the run was grown on so that no leaf is posed into a member or cable.
// What the studio leaves to the graphics card is done here on the CPU, by the same formulas:
//
//   stems    PlantView's wood geometry (wood.ts, buildWoodGeometry: one tube per stem, collars, shut ends, cut
//            faces) moved to the day by the wood program (shaders.ts, hortiWood): centre = contact + away * r,
//            surface = centre + normal * r * ring scale, r by the contract's thickening rule (adapter.ts
//            CLOCK_GLSL, the twin of core presence.ts stemRadiusM). Not done: the bark furrows (relief for a
//            bark material to give), the wind, and the swelling where a gardener's join closes over.
//   leaves   every leaf the core says is out on the day (presence.ts leafState, through RenderTimeline.leafDraw),
//            posed as PlantView poses it (its instance matrix: insertion, droop, twist, length, kept clear of the
//            timber; its blade hold; seated on the stem's surface at the stem's radius on the day), drawn as a
//            bent card (2 quads) spanning the blade of the taxon's own leaf model, UV 0..1 over it. Unfolding is
//            the leaf program's (narrowed and shrunk while it opens).
//   flowers  every inflorescence the core says is open (presence.ts flowerState), as the taxon's coarsest flower
//            model with its own vertex colours, placed and scaled as PlantView places it. Buds are counted, not drawn.
//
// Frame: the render contract's (x east, y north, z up, metres) written as glTF wants it, y up: (x, z, -y), which is
// also three.js's. Blender's glTF importer turns it back to z up, where it lands on releases/<snapshot>/bower.glb
// imported the same way. No offset is applied.
//
// Reading a 100 MB growth record is a heavy job on the 16 GB laptop: the run takes .heavy.lock at the top of the
// checkout (waiting while another job holds it) and gives it back when it ends, however it ends.
import { existsSync, mkdirSync, readFileSync, unlinkSync, writeFileSync, openSync, closeSync, writeSync } from 'node:fs';
import { dirname, join, resolve, relative } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { registerHooks } from 'node:module';
import { spawnSync } from 'node:child_process';
import v8 from 'node:v8';

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, '..', '..');
const HORTI = join(ROOT, 'Horti-code-ture');

// ---- the heap: the record wants more than Node's default ---------------------------------------------------------
if (v8.getHeapStatistics().heap_size_limit < 5e9 && !process.env.CINE_CHILD) {
  const r = spawnSync(process.execPath, ['--max-old-space-size=6144', ...process.execArgv, fileURLToPath(import.meta.url), ...process.argv.slice(2)], { stdio: 'inherit', env: { ...process.env, CINE_CHILD: '1' } });
  process.exit(r.status ?? 1);
}

// ---- arguments -----------------------------------------------------------------------------------------------------
const args = Object.fromEntries(process.argv.slice(2).map((a) => a.replace(/^--/, '').split(/=(.*)/s).slice(0, 2)).map(([k, v]) => [k, v ?? '1']));
/**
 * Summer days in leaf at years 1, 3, 6 and 10: each is the day of a frame of the existing reel
 * (collage/out/growth/six-bay-meadow-v2-rising/frames/frames.json) nearest mid-July of its year.
 *   136  2027-07-15  frame 0010 (day 136.579)
 *   858  2029-07-06  frame 0034
 *  1951  2032-07-03  frame 0079
 *  3415  2036-07-06  frame 0150, the reel's last
 */
const DEFAULT_DAYS = [136, 858, 1951, 3415];
const days = (args.days ? args.days.split(',').map(Number) : DEFAULT_DAYS).filter(Number.isFinite);
/** --reveal[=<lastDay>]: one file for an animation, every organ with the days it comes and goes (see revealExport). */
const REVEAL = args.reveal === undefined ? null : Number(args.reveal) > 1 ? Number(args.reveal) : 3415;
if (!days.length) throw new Error('--days= wants a list of day numbers, e.g. --days=136,858');
const growthPath = resolve(args.growth ?? join(ROOT, 'drawings-in-code/scenes/six-bay-meadow-v2/runs/place-10y-reel/growth.json'));
const outDir = resolve(args.out ?? join(ROOT, 'collage/out/cine/growth'));
const LOCK = join(ROOT, '.heavy.lock');

// ---- memory and time, for the report -------------------------------------------------------------------------------
const t0 = Date.now();
let peakRss = 0;
const sample = () => (peakRss = Math.max(peakRss, process.memoryUsage().rss));
const sampler = setInterval(sample, 250);
sampler.unref();
const log = (...m) => {
  sample();
  console.log(`[${((Date.now() - t0) / 1000).toFixed(1)}s ${(process.memoryUsage().rss / 2 ** 30).toFixed(2)} GB]`, ...m);
};

// ---- the lock ------------------------------------------------------------------------------------------------------
let holding = false;
const release = () => {
  if (!holding) return;
  holding = false;
  try {
    unlinkSync(LOCK);
  } catch {}
};
process.on('exit', release);
for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => process.exit(130));
async function takeLock() {
  if (process.env.CINE_LOCK_HELD) return; // run_chunks.sh holds the lock for this run and releases it after
  // looked at every few seconds, so as not to miss the moment between two jobs of one that takes it again and again;
  // said every half minute
  for (let waited = 0; ; waited += 3) {
    try {
      const fd = openSync(LOCK, 'wx');
      writeSync(fd, 'cine');
      closeSync(fd);
      holding = true;
      return;
    } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      let who = '';
      try {
        who = readFileSync(LOCK, 'utf8').trim();
      } catch {}
      if (waited % 30 === 0) log(`${relative(ROOT, LOCK)} is held${who ? ` by "${who}"` : ''}; waiting (${waited}s so far)`);
      await new Promise((r) => setTimeout(r, 3_000));
    }
  }
}

// ---- the simulator's viewer, read in place ---------------------------------------------------------------------------
// Its taxon looks import their species JSON without an import attribute (Vite allows that, Node does not): add it.
registerHooks({
  load(url, context, nextLoad) {
    if (url.endsWith('.json') && !context.importAttributes?.type) context = { ...context, importAttributes: { ...context.importAttributes, type: 'json' } };
    return nextLoad(url, context);
  },
});
const at = (p) => pathToFileURL(join(HORTI, p)).href;
const THREE = await import(at('node_modules/three/build/three.module.js'));
const core = await import(at('packages/core/src/index.ts'));
const { PlantView } = await import(at('packages/viewer/src/plant/view.ts'));
const { loadLooks, lookFor } = await import(at('packages/viewer/src/plant/registry.ts'));

const clamp01 = (x) => Math.min(1, Math.max(0, x));
const smoothstep = (a, b, x) => {
  const t = clamp01((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const mix = (a, b, t) => a + (b - a) * t;
const U16 = (x) => Math.round(clamp01(x) * 65535);
const mix3 = (a, b, t) => [mix(a[0], b[0], t), mix(a[1], b[1], t), mix(a[2], b[2], t)];

// ---- a bent card over one leaf model's blade ---------------------------------------------------------------------------
/**
 * In the model's own frame (stalk along +z from the foot, length 1; three.js axes): the blade's extent across (x) and
 * along (z), and its fall (y) at the base, middle and tip, from the blade vertices of the finest model (aPart.w >= 0).
 * Pivot: where the blade turns on its stalk (one point for every model that holds its blade; for a compound leaf the
 * card's own midline, about which the leaf program's widening is taken).
 */
const CARDS = new Map();
function cardOf(asset, variant) {
  const key = `${asset.key}#${variant}`;
  let card = CARDS.get(key);
  if (card) return card;
  const g = asset.make(variant, 0);
  const P = g.attributes.position;
  const part = g.attributes.aPart;
  const blade = [];
  const pivots = new Map();
  for (let i = 0; i < P.count; i++) {
    if (part && part.getW(i) < 0) continue;
    blade.push([P.getX(i), P.getY(i), P.getZ(i)]);
    if (part) pivots.set(`${part.getX(i).toFixed(4)},${part.getY(i).toFixed(4)},${part.getZ(i).toFixed(4)}`, [part.getX(i), part.getY(i), part.getZ(i)]);
  }
  if (!blade.length) for (let i = 0; i < P.count; i++) blade.push([P.getX(i), P.getY(i), P.getZ(i)]);
  let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
  for (const [x, , z] of blade) {
    x0 = Math.min(x0, x);
    x1 = Math.max(x1, x);
    z0 = Math.min(z0, z);
    z1 = Math.max(z1, z);
  }
  const L = Math.max(1e-6, z1 - z0);
  const stations = [z0, (z0 + z1) / 2, z1].map((z) => {
    // the fall of the blade there: the mean height of the blade near it (the nearest third of its length)
    let sy = 0, n = 0;
    for (const v of blade) if (Math.abs(v[2] - z) <= L / 6) (sy += v[1]), n++;
    if (!n) {
      const near = blade.reduce((a, b) => (Math.abs(b[2] - z) < Math.abs(a[2] - z) ? b : a));
      sy = near[1];
      n = 1;
    }
    return { z, y: sy / n };
  });
  const single = pivots.size === 1 ? [...pivots.values()][0] : null;
  // six corners: (left, right) at base, middle, tip; uv u across, v from base to tip
  const verts = [];
  const uvs = [];
  const piv = [];
  for (let s = 0; s < 3; s++)
    for (const [x, u] of [[x0, 0], [x1, 1]]) {
      verts.push([x, stations[s].y, stations[s].z]);
      uvs.push([u, s / 2]);
      piv.push(single ?? [(x0 + x1) / 2, stations[s].y, stations[s].z]);
    }
  g.dispose();
  card = { verts, uvs, piv, width: x1 - x0, length: L, blade0: z0, pivots: pivots.size };
  CARDS.set(key, card);
  return card;
}
/** Below this drawn radius (m) a stem's collar is not kept as rings of its own in the file: drawing detail only. */
const COLLAR_UNSEEN = 0.004;
// 2 quads, 4 triangles: corners 0 1 / 2 3 / 4 5
const CARD_TRIS = [0, 1, 3, 0, 3, 2, 2, 3, 5, 2, 5, 4];

// ---- colours ---------------------------------------------------------------------------------------------------------
/** A colour from a flower's description, by the first colour word it uses: a suggestion for a material, linear RGB. */
const FLOWER_WORDS = [
  [/white|ivory/i, [0.85, 0.84, 0.78]],
  [/cream/i, [0.83, 0.78, 0.58]],
  [/yellow|gold/i, [0.85, 0.62, 0.1]],
  [/orange|apricot/i, [0.85, 0.3, 0.05]],
  [/scarlet|crimson|red/i, [0.6, 0.04, 0.03]],
  [/pink|rose/i, [0.8, 0.35, 0.45]],
  [/lilac|lavender|mauve/i, [0.45, 0.32, 0.65]],
  [/violet|purple/i, [0.25, 0.08, 0.4]],
  [/blue/i, [0.15, 0.2, 0.6]],
  [/green/i, [0.35, 0.45, 0.15]],
];
const flowerColourOf = (text) => FLOWER_WORDS.find(([re]) => re.test(text ?? ''))?.[1] ?? [0.8, 0.8, 0.75];

// ---- glb ---------------------------------------------------------------------------------------------------------------
/** A minimal glTF 2.0 binary: one node per mesh, one primitive each, one material each. */
function writeGlb(file, meshes, extras) {
  const json = { asset: { version: '2.0', generator: 'collage/cine/export_growth.mjs' }, scene: 0, scenes: [{ name: 'growth', nodes: [], extras }], nodes: [], meshes: [], materials: [], accessors: [], bufferViews: [], buffers: [] };
  const chunks = [];
  let offset = 0;
  const view = (typed, target) => {
    const bytes = new Uint8Array(typed.buffer, typed.byteOffset, typed.byteLength);
    const pad = (4 - (bytes.byteLength % 4)) % 4;
    json.bufferViews.push({ buffer: 0, byteOffset: offset, byteLength: bytes.byteLength, ...(target ? { target } : {}) });
    chunks.push(bytes);
    if (pad) chunks.push(new Uint8Array(pad));
    offset += bytes.byteLength + pad;
    return json.bufferViews.length - 1;
  };
  const accessor = (typed, type, size, { minmax = false, target = 34962 } = {}) => {
    const acc = { bufferView: view(typed, target), componentType: typed instanceof Uint32Array ? 5125 : typed instanceof Uint16Array ? 5123 : 5126, count: typed.length / size, type };
    // 16-bit vertex attributes are unit values (glTF 2.0 allows them, normalized, for TEXCOORD_n and COLOR_n)
    if (typed instanceof Uint16Array && target === 34962) acc.normalized = true;
    if (minmax) {
      const mn = Array(size).fill(Infinity), mx = Array(size).fill(-Infinity);
      for (let i = 0; i < typed.length; i++) {
        const k = i % size;
        if (typed[i] < mn[k]) mn[k] = typed[i];
        if (typed[i] > mx[k]) mx[k] = typed[i];
      }
      acc.min = mn;
      acc.max = mx;
    }
    json.accessors.push(acc);
    return json.accessors.length - 1;
  };
  for (const m of meshes) {
    if (!m.index.length) continue;
    const attributes = { POSITION: accessor(m.position, 'VEC3', 3, { minmax: true }) };
    if (m.normal) attributes.NORMAL = accessor(m.normal, 'VEC3', 3);
    if (m.uv) attributes.TEXCOORD_0 = accessor(m.uv, 'VEC2', 2);
    if (m.uv1) attributes.TEXCOORD_1 = accessor(m.uv1, 'VEC2', 2);
    if (m.uv2) attributes.TEXCOORD_2 = accessor(m.uv2, 'VEC2', 2);
    if (m.color) attributes.COLOR_0 = m.color instanceof Uint16Array ? accessor(m.color, 'VEC4', 4) : accessor(m.color, 'VEC3', 3);
    // custom vertex attributes (glTF: names begin with an underscore); Blender's importer keeps them as attributes
    for (const [nm, [typed, size]] of Object.entries(m.custom ?? {})) attributes[nm] = accessor(typed, { 1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4' }[size], size);
    const indices = accessor(m.index, 'SCALAR', 1, { target: 34963 });
    json.materials.push({ name: m.name, doubleSided: !!m.doubleSided, pbrMetallicRoughness: { baseColorFactor: [...m.base, 1], metallicFactor: 0, roughnessFactor: m.roughness ?? 0.8 } });
    json.meshes.push({ name: m.name, primitives: [{ attributes, indices, material: json.materials.length - 1, mode: 4 }], extras: m.extras });
    json.nodes.push({ name: m.name, mesh: json.meshes.length - 1, extras: m.extras });
    json.scenes[0].nodes.push(json.nodes.length - 1);
  }
  json.buffers.push({ byteLength: offset });
  let text = Buffer.from(JSON.stringify(json), 'utf8');
  if (text.length % 4) text = Buffer.concat([text, Buffer.alloc(4 - (text.length % 4), 0x20)]);
  const total = 12 + 8 + text.length + 8 + offset;
  const head = Buffer.alloc(20);
  head.writeUInt32LE(0x46546c67, 0);
  head.writeUInt32LE(2, 4);
  head.writeUInt32LE(total, 8);
  head.writeUInt32LE(text.length, 12);
  head.writeUInt32LE(0x4e4f534a, 16);
  const binHead = Buffer.alloc(8);
  binHead.writeUInt32LE(offset, 0);
  binHead.writeUInt32LE(0x004e4942, 4);
  writeFileSync(file, Buffer.concat([head, text, binHead, ...chunks.map((c) => Buffer.from(c.buffer, c.byteOffset, c.byteLength))]));
  return total;
}

/** Grows typed arrays as it is pushed to. */
class Grow {
  constructor(Kind = Float32Array) {
    this.Kind = Kind;
    this.a = new Kind(1 << 16);
    this.n = 0;
  }
  push(...v) {
    if (this.n + v.length > this.a.length) {
      const b = new this.Kind(Math.max(this.a.length * 2, this.n + v.length));
      b.set(this.a);
      this.a = b;
    }
    for (const x of v) this.a[this.n++] = x;
  }
  done() {
    return this.a.slice(0, this.n);
  }
}

/**
 * The stems in a wood geometry (wood.ts, buildWoodGeometry), read back from its index: each stem is `m` rings of `rs`
 * vertices from `base`, and its quads are written row by row, the first quad of row k starting at base + k * rs.
 */
function ringsOfWood(I) {
  const stems = [];
  let f = 0;
  while (f < I.length) {
    const base = I[f];
    const rs = I[f + 2] - I[f];
    const radial = rs - 1;
    let k = 0;
    while (f < I.length && I[f] === base + k * rs && I[f + 2] - I[f] === rs) {
      f += radial * 6;
      k++;
    }
    if (!k) throw new Error('the wood geometry is not laid out as wood.ts lays it out');
    stems.push({ base, rs, m: k + 1 });
  }
  return stems;
}

// ---- one file for an animation ---------------------------------------------------------------------------------------
/** Stands for "not gone by the end of the run" in the reveal file's day attributes. */
const NEVER_DAY = 99999;
/** Flowers in the reveal file at most, in vertices: beyond it every season is sampled alike. */
const FLOWER_BUDGET = 600_000;
/** In the reveal file a stretch of stem drawn as one may hold growth laid down over at most this many days. */
const REVEAL_DAYS_PER_RING = 6;

/**
 * --reveal=<L>: everything that has been on the plants by day L, in one glb, each vertex carrying the days it comes and
 * goes, so that an animation (Blender Geometry Nodes) can show any day d <= L from one mesh.
 *
 * Stems: every ring of the studio's wood (wood.ts) laid down by L, cut pieces included, and the ring after each tip (the
 * tip runs to it, as in the studio). POSITION is the vertex on day L. On day d it is
 *   POSITION + _AWAY * (r(d) - r(L)) + _RADIAL * (r(d) a(d) - r(L) a(L))      (_RADIAL's length is the ring scale)
 * with a(d) = 1 if _BORN <= d < _DIED else 0, and the contract's thickening rule
 *   r(d) = (tip + max(_RFINAL - tip, 0) * clamp((d - _BORN) / max(lastDay - _BORN, 1), 0, 1) ^ exponent) * clamp(d - _BORN, 0, 1)
 * (tip, exponent and lastDay, the record's last day, in the sidecar). r depends on nothing but the vertex's own days.
 * Leaves: one card per time a leaf is out (a deciduous leaf once a summer), with its days: _BORN it begins to unfold,
 * _OPEN fully open, _TURN autumn colour begins, _TURNED full colour, _DIED gone. Flowers: _BORN (bud lengthens), _OPEN,
 * _DIED (petals fallen).
 */
function revealExport({ data, view, t, wood, taxa, taxonInfo, plantById, lastDayReveal: L, tip, exp, lastDay }) {
  const rAt = (born, fin, d) => (tip + Math.max(fin - tip, 0) * Math.pow(clamp01((d - born) / Math.max(lastDay - born, 1)), exp)) * clamp01(d - born);
  const dayOf = (x) => (x < 0 || x >= 1e8 ? NEVER_DAY : x);
  const meshes = [];
  const counts = { stems: {}, leaves: {}, flowers: {} };

  // ---- stems ---------------------------------------------------------------------------------------------------------
  let stemPieces = 0, stemPiecesGone = 0;
  for (const mesh of wood) {
    const taxonId = mesh.name.slice('stems:'.length);
    const g = mesh.geometry;
    const P = g.attributes.position.array, N = g.attributes.normal.array, UV = g.attributes.uv.array;
    const LIFE = g.attributes.aLife.array, SUP = g.attributes.aSup.array;
    mesh.userData.stems ??= ringsOfWood(g.index.array);
    const nv = P.length / 3;
    // each vertex on day L, and its centre
    const out = new Float32Array(nv * 3), cen = new Float32Array(nv * 3), rL = new Float32Array(nv);
    for (let v = 0; v < nv; v++) {
      const born = LIFE[4 * v], died = dayOf(LIFE[4 * v + 1]), fin = LIFE[4 * v + 2], w = SUP[4 * v + 3];
      const a = born <= L && L <= died - 0.001 ? 1 : 0;
      const r = rAt(born, fin, L);
      const k = r * (w >= 0 ? w : 1) * a;
      for (let o = 0; o < 3; o++) {
        cen[3 * v + o] = P[3 * v + o] + SUP[4 * v + o] * r;
        out[3 * v + o] = cen[3 * v + o] + N[3 * v + o] * k;
      }
      // the radius it is judged by when rings are merged: its own on L, or on the day it went
      rL[v] = rAt(born, fin, Math.min(L, died));
    }
    const tri = new Grow(Uint32Array);
    for (const { base, rs, m } of mesh.userData.stems) {
      const at = (k) => base + k * rs;
      const born = (k) => LIFE[4 * at(k)];
      const died = (k) => dayOf(LIFE[4 * at(k) + 1]);
      let last = -1;
      for (let k = 0; k < m; k++) if (born(k) <= L) last = k;
      if (last < 0) continue;
      stemPieces++;
      if (died(0) <= L) stemPiecesGone++;
      const end = Math.min(m - 1, last + 1);
      const plain = (k) => {
        const w = SUP[4 * at(k) + 3];
        return w === 1 || (w > 0 && k > 0 && k < end && rL[at(k)] < COLLAR_UNSEEN);
      };
      // As for a day, but a run is merged only where it was laid down within REVEAL_DAYS_PER_RING days and goes on the
      // same day: a threshold sweeping through the days then lengthens a shoot a few days' growth at a time.
      const kept = [0];
      let a = 0;
      while (a < end) {
        let b = a + 1;
        if (plain(a) && plain(b) && born(b) <= L && died(b) === died(a) && born(b) - born(a) <= REVEAL_DAYS_PER_RING) {
          for (let c = b + 1; c <= end; c++) {
            if (!plain(c) || born(c) > L || died(c) !== died(a) || born(c) - born(a) > REVEAL_DAYS_PER_RING) break;
            const va = at(a), vc = at(c);
            const dx = cen[3 * vc] - cen[3 * va], dy = cen[3 * vc + 1] - cen[3 * va + 1], dz = cen[3 * vc + 2] - cen[3 * va + 2];
            const l2 = dx * dx + dy * dy + dz * dz;
            if (l2 > 0.09) break;
            let ok = true;
            for (let i = a + 1; i < c && ok; i++) {
              const vi = at(i);
              const f = l2 > 0 ? clamp01(((cen[3 * vi] - cen[3 * va]) * dx + (cen[3 * vi + 1] - cen[3 * va + 1]) * dy + (cen[3 * vi + 2] - cen[3 * va + 2]) * dz) / l2) : 0;
              const off = Math.hypot(cen[3 * va] + dx * f - cen[3 * vi], cen[3 * va + 1] + dy * f - cen[3 * vi + 1], cen[3 * va + 2] + dz * f - cen[3 * vi + 2]);
              const rLine = rL[va] + (rL[vc] - rL[va]) * ((i - a) / (c - a));
              if (off > Math.max(0.001, 0.3 * rL[vi]) || Math.abs(rL[vi] - rLine) > Math.max(0.0003, 0.12 * rL[vi])) ok = false;
            }
            if (!ok) break;
            b = c;
          }
        }
        kept.push(b);
        a = b;
      }
      for (let q = 0; q + 1 < kept.length; q++) {
        const r0 = at(kept[q]), r1 = at(kept[q + 1]);
        for (let j = 0; j < rs - 1; j++) tri.push(r0 + j, r0 + j + 1, r1 + j, r0 + j + 1, r1 + j + 1, r1 + j);
      }
    }
    const J = tri.done();
    const remap = new Int32Array(nv).fill(-1);
    let used = 0;
    for (const v of J) if (remap[v] < 0) remap[v] = used++;
    if (!used) continue;
    const index = new Uint32Array(J.length);
    for (let i = 0; i < J.length; i++) index[i] = remap[J[i]];
    const position = new Float32Array(used * 3), uv = new Float32Array(used * 2), away = new Float32Array(used * 3), radial = new Float32Array(used * 3);
    const bornA = new Float32Array(used), diedA = new Float32Array(used), finA = new Float32Array(used);
    for (let v = 0; v < nv; v++) {
      const j = remap[v];
      if (j < 0) continue;
      position.set(out.subarray(3 * v, 3 * v + 3), 3 * j);
      uv.set(UV.subarray(2 * v, 2 * v + 2), 2 * j);
      away[3 * j] = SUP[4 * v];
      away[3 * j + 1] = SUP[4 * v + 1];
      away[3 * j + 2] = SUP[4 * v + 2];
      // _RADIAL carries the ring's scale as its length (0 a shut end, more than 1 a collar)
      const w = SUP[4 * v + 3];
      const sc = w >= 0 ? w : 1;
      radial[3 * j] = N[3 * v] * sc;
      radial[3 * j + 1] = N[3 * v + 1] * sc;
      radial[3 * j + 2] = N[3 * v + 2] * sc;
      bornA[j] = LIFE[4 * v];
      diedA[j] = dayOf(LIFE[4 * v + 1]);
      finA[j] = LIFE[4 * v + 2];
    }
    const look = lookFor(taxonId);
    counts.stems[`stems.${taxonId}`] = { vertices: used, triangles: index.length / 3 };
    meshes.push({ name: `stems.${taxonId}`, position, uv, index, custom: { _BORN: [bornA, 1], _DIED: [diedA, 1], _RFINAL: [finA, 1], _AWAY: [away, 3], _RADIAL: [radial, 3] }, base: look.wood.mature, roughness: look.wood.roughness, extras: { kind: 'stems', taxonId } });
  }
  log(`reveal: stems done, ${stemPieces} stem pieces (${stemPiecesGone} gone by day ${L})`);

  // ---- leaves: each time a leaf is out ----------------------------------------------------------------------------------
  const leafMeshes = new Map();
  let intervals = 0, fallen = 0;
  const STEP = 5;
  for (const { asset, look, pool } of view.leafPools) {
    const taxonId = look.taxonId;
    const form = asset.key.split('/')[1] ?? 'leaf';
    let m = leafMeshes.get(asset.key);
    if (!m) leafMeshes.set(asset.key, (m = { taxonId, asset, form, pos: new Grow(), uv: new Grow(Uint16Array), uv1: new Grow(Uint16Array), col: new Grow(Uint16Array), idx: new Grow(Uint32Array), days: [new Grow(), new Grow(), new Grow(), new Grow(), new Grow()], n: 0 }));
    const pal = asset.palette;
    const Mx = new THREE.Matrix4();
    const v3 = new THREE.Vector3();
    for (const r of pool.records) {
      const leaf = r.leaf;
      if (leaf.bornDay > L) continue;
      const end = Math.min(leaf.removedDay >= 0 ? leaf.removedDay : lastDay, lastDay);
      const on = (d) => t.leafDraw(leaf, d).visible;
      // the days it is out: sampled every few days, each change found to the day
      const spans = [];
      let prev = leaf.bornDay - 1, prevOn = false, cur = null;
      for (let d = leaf.bornDay; ; d += STEP) {
        const dd = Math.min(d, end);
        const o = on(dd);
        if (o !== prevOn) {
          let lo = prev, hi = dd;
          while (hi - lo > 1) {
            const mid = Math.floor((lo + hi) / 2);
            if (on(mid) === prevOn) lo = mid;
            else hi = mid;
          }
          if (o) cur = { s: hi };
          else {
            cur.e = hi;
            spans.push(cur);
            cur = null;
          }
          prevOn = o;
        }
        prev = dd;
        if (dd >= end) break;
      }
      if (cur) {
        cur.e = NEVER_DAY; // out on the record's last day
        spans.push(cur);
      }
      for (const sp of spans) {
        if (sp.s > L) continue;
        const stop = Math.min(sp.e, lastDay + 1);
        // first day with predicate true in [lo, hi), else NEVER_DAY (predicate rises once and stays)
        const first = (lo, hi, pred) => {
          if (hi <= lo || !pred(hi - 1)) return NEVER_DAY;
          let a = lo - 1, b = hi - 1;
          while (b - a > 1) {
            const mid = Math.floor((a + b) / 2);
            if (pred(mid)) b = mid;
            else a = mid;
          }
          return b;
        };
        const opened = first(sp.s, stop, (d) => t.leafDraw(leaf, d).expansion >= 1);
        const turn = first(Math.min(opened, stop), stop, (d) => t.leafDraw(leaf, d).colour > 0);
        const turned = turn === NEVER_DAY ? NEVER_DAY : first(turn, stop, (d) => t.leafDraw(leaf, d).colour >= 1);
        // the card fully open, seated on its stem as thick as it is on its last day out (or on L)
        const seatDay = Math.min(stop - 1, L);
        const card = cardOf(asset, r.variant);
        const breadth = r.a[3];
        const qx = r.a[16], qy = r.a[17], qz = r.a[18], qw = r.a[19];
        const radius = r.stem ? t.stemRadiusM(r.stem, r.pointIndex, seatDay) : 0;
        Mx.fromArray(r.m);
        // a flat card here (its base and tip corners), not the bent one of a day file: a third fewer vertices in a file
        // that holds every summer's leaves
        const base = m.n * 4;
        for (const k of [0, 1, 4, 5]) {
          const [px, py, pz] = card.piv[k];
          let rx = (card.verts[k][0] - px) * (1 + breadth), ry = card.verts[k][1] - py, rz = card.verts[k][2] - pz;
          const cx1 = qy * rz - qz * ry + qw * rx, cy1 = qz * rx - qx * rz + qw * ry, cz1 = qx * ry - qy * rx + qw * rz;
          rx += 2 * (qy * cz1 - qz * cy1);
          ry += 2 * (qz * cx1 - qx * cz1);
          rz += 2 * (qx * cy1 - qy * cx1);
          v3.set(px + rx, py + ry, pz + rz).applyMatrix4(Mx);
          m.pos.push(v3.x + r.outX * radius, v3.y + r.outY * radius, v3.z + r.outZ * radius);
          m.uv.push(U16(card.uvs[k][0]), U16(1 - card.uvs[k][1]));
        }
        for (const i of [0, 1, 3, 0, 3, 2]) m.idx.push(base + i);
        // its summer colour; young and autumn colours are in the sidecar, to be mixed in by the days
        const c = mix3(pal.greenA, pal.greenB, r.rank);
        const tone = r.c[0];
        const dd = [sp.s, opened, turn, turned, sp.e];
        for (let k = 0; k < 4; k++) {
          m.col.push(U16(c[0] * tone), U16(c[1] * tone), U16(c[2] * tone), 65535);
          m.uv1.push(U16(r.rank), U16(1));
          for (let q = 0; q < 5; q++) m.days[q].push(dd[q]);
        }
        m.n++;
        intervals++;
        if (sp.e <= L) fallen++;
      }
    }
  }
  const leafPalettes = {};
  for (const m of leafMeshes.values()) {
    if (!m.n) continue;
    const nm = m.form === 'leaf' ? `leaves.${m.taxonId}` : `leaves.${m.taxonId}.${m.form}`;
    const [b, o, tu, td, d] = m.days.map((g) => g.done());
    counts.leaves[nm] = m.n;
    leafPalettes[nm] = m.asset.palette;
    meshes.push({ name: nm, position: m.pos.done(), uv: m.uv.done(), uv1: m.uv1.done(), color: m.col.done(), index: m.idx.done(), custom: { _BORN: [b, 1], _OPEN: [o, 1], _TURN: [tu, 1], _TURNED: [td, 1], _DIED: [d, 1] }, base: mix3(m.asset.palette.greenA, m.asset.palette.greenB, 0.5), roughness: m.asset.roughness, doubleSided: true, extras: { kind: 'leaves', taxonId: m.taxonId, form: m.form } });
  }
  log(`reveal: leaves done, ${intervals} leaf-seasons (${fallen} fallen by day ${L})`);

  // ---- flowers -------------------------------------------------------------------------------------------------------
  const flowerGeo = new Map();
  const geoOf = (asset, variant) => {
    const k = `${asset.key}#${variant}`;
    let g = flowerGeo.get(k);
    if (!g) flowerGeo.set(k, (g = asset.make(variant, asset.lods - 1)));
    return g;
  };
  let allVerts = 0;
  for (const { asset, pool } of view.flowerPools)
    for (const r of pool.records)
      if (r.flower.developDay <= L) {
        const n = geoOf(asset, r.variant).attributes.position.count;
        allVerts += n;
      }
  const share = Math.min(1, FLOWER_BUDGET / Math.max(1, allVerts));
  let flowersIn = 0, flowersAll = 0;
  for (const { asset, pool } of view.flowerPools) {
    const taxonId = asset.key.split('/')[0];
    const pos = new Grow(), nor = new Grow(), col = new Grow(), idx = new Grow(Uint32Array), days = [new Grow(), new Grow(), new Grow()];
    let nverts = 0;
    const Mx = new THREE.Matrix4(), nm3 = new THREE.Matrix3(), v3 = new THREE.Vector3();
    pool.records.forEach((r, n) => {
      const f = r.flower;
      if (f.developDay > L) return;
      flowersAll++;
      if (share < 1 && hash01(n, f.developDay) >= share) return;
      flowersIn++;
      const g = geoOf(asset, r.variant);
      Mx.fromArray(r.m);
      nm3.getNormalMatrix(Mx);
      const P = g.attributes.position, Nn = g.attributes.normal, C = g.attributes.color;
      const dd = [f.developDay, f.openDay, f.spentDay >= 0 ? f.spentDay : NEVER_DAY];
      for (let i = 0; i < P.count; i++) {
        v3.fromBufferAttribute(P, i).applyMatrix4(Mx);
        pos.push(v3.x, v3.y, v3.z);
        if (Nn) {
          v3.fromBufferAttribute(Nn, i).applyMatrix3(nm3).normalize();
          nor.push(v3.x, v3.y, v3.z);
        }
        if (C) col.push(C.getX(i) * r.c[0], C.getY(i) * r.c[1], C.getZ(i) * r.c[2]);
        else col.push(...flowerColourOf(taxonInfo[taxonId]?.flowerDisplay));
        for (let q = 0; q < 3; q++) days[q].push(dd[q]);
      }
      if (g.index) for (let i = 0; i < g.index.count; i++) idx.push(nverts + g.index.getX(i));
      else for (let i = 0; i < P.count; i++) idx.push(nverts + i);
      nverts += P.count;
    });
    if (!nverts) continue;
    const form = asset.key.split('/')[1];
    const nm = form && form !== 'flower' ? `flowers.${taxonId}.${form}` : `flowers.${taxonId}`;
    const [b, o, d] = days.map((g) => g.done());
    counts.flowers[nm] = { vertices: nverts };
    meshes.push({ name: nm, position: pos.done(), normal: nor.n ? nor.done() : undefined, color: col.done(), index: idx.done(), custom: { _BORN: [b, 1], _OPEN: [o, 1], _DIED: [d, 1] }, base: flowerColourOf(taxonInfo[taxonId]?.flowerDisplay), roughness: 0.6, doubleSided: true, extras: { kind: 'flowers', taxonId } });
  }
  log(`reveal: flowers done, ${flowersIn} of ${flowersAll} (${share < 1 ? `sampled at ${(share * 100).toFixed(1)}%` : 'all'})`);

  // ---- write ---------------------------------------------------------------------------------------------------------
  const name = `reveal-${String(Math.round(L)).padStart(4, '0')}`;
  const glbFile = join(outDir, `${name}.glb`);
  const bytes = writeGlb(glbFile, meshes, { revealTo: L, start: data.start });
  const sidecar = {
    file: relative(ROOT, glbFile).replaceAll('\\', '/'),
    revealTo: L,
    start: data.start,
    frame: 'glTF, y up: (x, z, -y) of the contract frame (x east, y north, z up, metres). Blender glTF import gives back x east, y north, z up.',
    neverDay: NEVER_DAY,
    thickening: { tipRadiusM: tip, exponent: exp, lastDay },
    stems: {
      pieces: stemPieces,
      piecesGoneByRevealDay: stemPiecesGone,
      position: 'POSITION is the vertex on day revealTo',
      attributes: { _BORN: 'day the ring was laid down', _DIED: `day it was cut away (${NEVER_DAY}: never)`, _RFINAL: 'its radius on the last day of the record, m', _AWAY: 'unit direction from its support out to the stem centre (0 where unsupported)', _RADIAL: 'direction from the centre out to this vertex, its length the ring scale (1 plain, 0 a shut end, more than 1 a collar)' },
      radius: 'r(d) = (tip + max(_RFINAL - tip, 0) * clamp((d - _BORN) / max(lastDay - _BORN, 1), 0, 1) ^ exponent) * clamp(d - _BORN, 0, 1)',
      alive: 'a(d) = 1 if _BORN <= d < _DIED else 0',
      positionOnDay: 'POSITION + _AWAY * (r(d) - r(L)) + _RADIAL * (r(d) * a(d) - r(L) * a(L)), L = revealTo',
      ringsMerged: `a stretch drawn as one tube holds at most ${REVEAL_DAYS_PER_RING} days of growth, so a shoot lengthens in steps of up to that`,
      uv0: 'bark UV as in the day files; age of the wood on day d is d - _BORN, its radius r(d)',
      meshes: counts.stems,
    },
    leaves: {
      seasons: intervals,
      fallenByRevealDay: fallen,
      attributes: { _BORN: 'day it begins to unfold', _OPEN: 'day it is fully open', _TURN: `day autumn colour begins (${NEVER_DAY}: not before it goes)`, _TURNED: 'day of full autumn colour', _DIED: `day it is gone (fallen, cut or shed; ${NEVER_DAY}: still on at the end of the record)` },
      drawn: 'a flat card (4 vertices; the day files bend theirs through the middle), fully open, seated on its stem at the stem radius of its last day out (or of revealTo). Unfolded share on day d: clamp((d - _BORN) / max(_OPEN - _BORN, 1), 0, 1); the studio also narrows a leaf to a quarter of its width while it unfolds.',
      colour: 'COLOR_0 is the summer colour (palette green times leaf tone); mix towards palette.young by (1 - unfolded) * 0.85 and towards mix(autumnA, autumnB, random^2) by clamp((d - _TURN) / max(_TURNED - _TURN, 1), 0, 1). TEXCOORD_1.x (Blender UVMap index 1, x) is the leaf random; its y is 0 here.',
      palettes: leafPalettes,
      meshes: counts.leaves,
    },
    flowers: {
      included: flowersIn,
      ofAll: flowersAll,
      sampling: share < 1 ? `every season sampled alike at ${(share * 100).toFixed(1)}% (deterministic), to keep the file in bounds: multiply counts by ${(1 / share).toFixed(1)} for the record` : 'all',
      attributes: { _BORN: 'day the bud begins to lengthen', _OPEN: 'day it opens', _DIED: `day its petals have fallen (${NEVER_DAY}: not by the end of the record)` },
      drawn: 'the coarsest flower model, fully open',
      meshes: counts.flowers,
    },
    bytes,
  };
  writeFileSync(join(outDir, `${name}.json`), JSON.stringify(sidecar, null, 1));
  log(`${name}: ${(bytes / 2 ** 20).toFixed(1)} MB`);
}
const hash01 = (a, b) => {
  let h = (a * 374761393 + b * 668265263) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
};

// =====================================================================================================================
await takeLock();
let exitCode = 0;
try {
  log(`reading ${relative(ROOT, growthPath)}`);
  const data = JSON.parse(readFileSync(growthPath, 'utf8'));
  log(`contract ${data.contract}, ${data.plants.length} plants, ${data.stems.length} stems, ${data.leaves.length} leaves, ${data.flowers.length} flowers, ${data.fruits?.length ?? 0} fruit, ${data.appendages?.length ?? 0} appendages, ${data.joins?.length ?? 0} joins; days 0..${data.lastDay} from ${data.start}`);
  if (data.frame !== 'right-handed, metres, x east, y north, z up') throw new Error(`unexpected frame "${data.frame}"`);

  // the building the run was grown on, as the studio reads it (main.ts): run.json names the description in the scene
  const runDir = dirname(growthPath);
  const sceneDir = resolve(runDir, '..', '..');
  let timber;
  let builtAs = 'bower.json';
  try {
    builtAs = JSON.parse(readFileSync(join(runDir, 'run.json'), 'utf8')).bower ?? 'bower.json';
  } catch {}
  const described = existsSync(join(sceneDir, builtAs)) ? JSON.parse(readFileSync(join(sceneDir, builtAs), 'utf8')) : null;
  if (described) timber = new core.Timber(core.readBower(described, builtAs).bower);
  else log(`no ${builtAs} beside the run: leaves are kept only out of their own support, as the studio does on a tour`);

  await loadLooks([...new Set(data.plants.map((p) => p.taxonId))]);
  // PlantView wants materials; only their existence matters here
  const plain = () => new THREE.MeshBasicMaterial();
  const mats = { wood: () => ({ material: plain(), depth: plain() }), leaf: () => [plain(), plain(), plain()], flower: plain, fruit: plain, appendage: plain };
  log(`posing every organ as the studio does (PlantView${timber ? `, kept clear of ${builtAs}` : ''})`);
  const view = new PlantView(data, mats, timber ? { timber } : {});
  const t = view.timeline;
  log(`posed: ${view.leavesHidden} leaves the studio does not draw (no turn keeps them clear of the timber)`);
  if (view.provisionalLooks.length) log(`drawn with the stand-in look: ${view.provisionalLooks.join(', ')}`);
  if (view.withoutFlowers.length) log(`no flower model: ${view.withoutFlowers.join(', ')}`);

  const plantById = new Map(data.plants.map((p) => [p.id, p]));
  const taxa = [...new Set(data.plants.map((p) => p.taxonId))];
  const taxonInfo = Object.fromEntries(
    taxa.map((id) => {
      const ps = data.plants.filter((p) => p.taxonId === id);
      return [id, { label: ps[0].label, plants: ps.map((p) => p.id), leafHabit: ps[0].leafHabit, flowerDisplay: ps[0].flowerDisplay }];
    }),
  );
  const wood = view.group.children.filter((c) => c.isMesh && c.name.startsWith('stems:'));
  const tip = data.thickening.tipRadiusMm / 1000;
  const exp = data.thickening.exponent;
  const lastDay = Math.max(1, data.lastDay);
  const stemsByPlant = new Map();
  for (const s of data.stems) {
    if (!stemsByPlant.has(s.plantId)) stemsByPlant.set(s.plantId, []);
    stemsByPlant.get(s.plantId).push(s);
  }
  mkdirSync(outDir, { recursive: true });
  const flowerGeo = new Map();

  if (REVEAL !== null) revealExport({ data, view, t, wood, taxa, taxonInfo, plantById, lastDayReveal: REVEAL, tip, exp, lastDay });
  for (const day of REVEAL !== null ? [] : days) {
    t.apply(day);
    const name = `day-${String(Math.round(day)).padStart(4, '0')}`;
    const date = t.calendar.dateOf(Math.floor(day));
    const iso = `${date.year}-${String(date.month).padStart(2, '0')}-${String(date.dayOfMonth).padStart(2, '0')}`;
    const meshes = [];
    const perTaxon = Object.fromEntries(taxa.map((id) => [id, { stems: 0, stemLengthM: 0, maxRadiusMm: 0, leaves: 0, leavesYoung: 0, leavesTurning: 0, flowersOpen: 0, flowersInBud: 0, fruit: 0 }]));
    const box = { min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] };
    const grow = (x, y, z) => {
      if (x < box.min[0]) box.min[0] = x;
      if (y < box.min[1]) box.min[1] = y;
      if (z < box.min[2]) box.min[2] = z;
      if (x > box.max[0]) box.max[0] = x;
      if (y > box.max[1]) box.max[1] = y;
      if (z > box.max[2]) box.max[2] = z;
    };

    // ---- stems: counts and lengths, from the data itself -------------------------------------------------------------
    const perPlant = {};
    for (const [plantId, stems] of stemsByPlant) {
      const taxonId = plantById.get(plantId)?.taxonId;
      const rec = { stems: 0, stemLengthM: 0, baseRadiusMm: 0 };
      for (const s of stems) {
        if (s.bornDay.length < 2) continue;
        if (s.bornDay[0] <= day && (s.removedDay[0] < 0 || day < s.removedDay[0])) rec.stems++;
        for (let i = 0; i < s.bornDay.length; i++) {
          if (!core.stemPointAlive(s, i, day)) continue;
          const r = core.stemRadiusM(data, s, i, day);
          if (s.parentId === null && i === 0) rec.baseRadiusMm = Math.max(rec.baseRadiusMm, r * 1000);
          if (taxonId) perTaxon[taxonId].maxRadiusMm = Math.max(perTaxon[taxonId].maxRadiusMm, r * 1000);
          if (i > 0 && core.stemPointAlive(s, i - 1, day)) rec.stemLengthM += Math.hypot(s.contact[3 * i] - s.contact[3 * i - 3], s.contact[3 * i + 1] - s.contact[3 * i - 2], s.contact[3 * i + 2] - s.contact[3 * i - 1]);
        }
      }
      // where the plant comes out of the ground (its first stem's first point, contract frame, z up) against its bed
      const first = stems.find((s) => s.parentId === null) ?? stems[0];
      const station = described?.stations?.find((st) => st.id === plantById.get(plantId)?.stationId);
      const foot = first ? [first.contact[0], first.contact[1], first.contact[2]] : null;
      perPlant[plantId] = { taxonId, stems: rec.stems, stemLengthM: +rec.stemLengthM.toFixed(2), baseRadiusMm: +rec.baseRadiusMm.toFixed(1), footZUp: foot?.map((x) => +x.toFixed(3)), bed: station?.id, bedZUp: station?.position, footFromBedM: foot && station ? +Math.hypot(foot[0] - station.position[0], foot[1] - station.position[1], foot[2] - station.position[2]).toFixed(3) : null };
      if (taxonId) {
        perTaxon[taxonId].stems += rec.stems;
        perTaxon[taxonId].stemLengthM += rec.stemLengthM;
      }
    }

    // ---- stems: the studio's tubes, moved to the day -----------------------------------------------------------------
    for (const mesh of wood) {
      const taxonId = mesh.name.slice('stems:'.length);
      const g = mesh.geometry;
      const P = g.attributes.position.array, N = g.attributes.normal.array, UV = g.attributes.uv.array;
      const LIFE = g.attributes.aLife.array, SUP = g.attributes.aSup.array;
      const I = g.index.array;
      const nv = P.length / 3;
      const out = new Float32Array(nv * 3);
      const drawn = new Float32Array(nv); // r * scale * alive: 0 where a ring is shut or gone
      const alive = new Uint8Array(nv);
      for (let v = 0; v < nv; v++) {
        const born = LIFE[4 * v], removed = LIFE[4 * v + 1] < 0 ? 1e9 : LIFE[4 * v + 1], fin = LIFE[4 * v + 2];
        const a = born <= day && day <= removed - 0.001 ? 1 : 0;
        const age = clamp01((day - born) / Math.max(lastDay - born, 1));
        const r = (tip + Math.max(fin - tip, 0) * Math.pow(age, exp)) * clamp01(day - born);
        const w = SUP[4 * v + 3];
        const scale = w >= 0 ? w : 1;
        const k = r * scale * a;
        out[3 * v] = P[3 * v] + SUP[4 * v] * r + N[3 * v] * k;
        out[3 * v + 1] = P[3 * v + 1] + SUP[4 * v + 1] * r + N[3 * v + 1] * k;
        out[3 * v + 2] = P[3 * v + 2] + SUP[4 * v + 2] * r + N[3 * v + 2] * k;
        drawn[v] = k;
        alive[v] = a;
      }
      // The studio lays a ring at every point of the record (a few cm apart). For a file, a run of rings that a
      // straight, evenly tapering tube would draw within 0.3 of the stem's radius is drawn as that tube. Rings
      // that are not plain (collar, shut end, cut face) and where a stem starts or stops showing are always kept.
      mesh.userData.stems ??= ringsOfWood(I);
      const tri = new Grow(Uint32Array);
      const cen = (v, o = 0) => out[3 * v + o] - N[3 * v + o] * drawn[v];
      for (const { base, rs, m } of mesh.userData.stems) {
        const radial = rs - 1;
        // a collar ring on a stem thinner than COLLAR_UNSEEN is let go too: there the swell is under a millimetre
        const plain = (k) => {
          const w = SUP[4 * (base + k * rs) + 3];
          return w === 1 || (w > 0 && k > 0 && k < m - 1 && drawn[base + k * rs] < COLLAR_UNSEEN);
        };
        const shows = (k) => drawn[base + k * rs] > 0;
        const kept = [0];
        let a = 0;
        while (a < m - 1) {
          let b = a + 1;
          if (plain(a) && plain(b) && shows(a) === shows(b)) {
            // extend b while every ring between a and b lies on the tube from a to b
            for (let c = b + 1; c < m; c++) {
              if (!plain(c) || shows(c) !== shows(a)) break;
              const va = base + a * rs, vc = base + c * rs;
              const ax = cen(va), ay = cen(va, 1), az = cen(va, 2);
              const dx = cen(vc) - ax, dy = cen(vc, 1) - ay, dz = cen(vc, 2) - az;
              const l2 = dx * dx + dy * dy + dz * dz;
              if (l2 > 0.25) break; // no stretch longer than half a metre
              let ok = true;
              for (let i = a + 1; i < c && ok; i++) {
                const vi = base + i * rs;
                const f = l2 > 0 ? clamp01(((cen(vi) - ax) * dx + (cen(vi, 1) - ay) * dy + (cen(vi, 2) - az) * dz) / l2) : 0;
                const off = Math.hypot(ax + dx * f - cen(vi), ay + dy * f - cen(vi, 1), az + dz * f - cen(vi, 2));
                const r = drawn[vi];
                const rLine = drawn[va] + (drawn[vc] - drawn[va]) * ((i - a) / (c - a));
                if (off > Math.max(0.001, 0.3 * r) || Math.abs(r - rLine) > Math.max(0.0003, 0.12 * r)) ok = false;
              }
              if (!ok) break;
              b = c;
            }
          }
          kept.push(b);
          a = b;
        }
        for (let q = 0; q + 1 < kept.length; q++) {
          const r0 = base + kept[q] * rs, r1 = base + kept[q + 1] * rs;
          for (let j = 0; j < radial; j++) tri.push(r0 + j, r0 + j + 1, r1 + j, r0 + j + 1, r1 + j + 1, r1 + j);
        }
      }
      const J = tri.done();
      // keep the triangles that show: some point of them there on the day, and not shut to a line
      const keep = new Grow(Uint32Array);
      const remap = new Int32Array(nv).fill(-1);
      let used = 0;
      for (let f = 0; f < J.length; f += 3) {
        const a = J[f], b = J[f + 1], c = J[f + 2];
        if (!(alive[a] | alive[b] | alive[c])) continue;
        if (drawn[a] === 0 && drawn[b] === 0 && drawn[c] === 0) continue;
        const ux = out[3 * b] - out[3 * a], uy = out[3 * b + 1] - out[3 * a + 1], uz = out[3 * b + 2] - out[3 * a + 2];
        const vx = out[3 * c] - out[3 * a], vy = out[3 * c + 1] - out[3 * a + 1], vz = out[3 * c + 2] - out[3 * a + 2];
        const cx = uy * vz - uz * vy, cy = uz * vx - ux * vz, cz = ux * vy - uy * vx;
        if (cx * cx + cy * cy + cz * cz < 1e-20) continue;
        for (const x of [a, b, c]) if (remap[x] < 0) remap[x] = used++;
        keep.push(remap[a], remap[b], remap[c]);
      }
      if (!used) continue;
      const position = new Float32Array(used * 3), normal = new Float32Array(used * 3), uv = new Float32Array(used * 2), uv1 = new Float32Array(used * 2);
      for (let v = 0; v < nv; v++) {
        const j = remap[v];
        if (j < 0) continue;
        position.set(out.subarray(3 * v, 3 * v + 3), 3 * j);
        normal.set(N.subarray(3 * v, 3 * v + 3), 3 * j);
        uv.set(UV.subarray(2 * v, 2 * v + 2), 2 * j);
        // age of the wood there, in years, and its radius on the day in cm: for a bark material to go from green shoot to old bark
        uv1[2 * j] = Math.max(0, day - LIFE[4 * v]) / 365.25;
        uv1[2 * j + 1] = 1 - drawn[v] * 100;
        grow(out[3 * v], out[3 * v + 1], out[3 * v + 2]);
      }
      const look = lookFor(taxonId);
      meshes.push({ name: `stems.${taxonId}`, position, normal, uv, uv1, index: keep.done(), base: look.wood.mature, roughness: look.wood.roughness, extras: { kind: 'stems', taxonId, uv1: 'as Blender reads it (glTF stores V flipped): x age of the wood in years, y its radius on the day in cm' } });
    }

    // ---- leaves ------------------------------------------------------------------------------------------------------
    const leafMeshes = new Map();
    for (const { asset, look, pool } of view.leafPools) {
      const taxonId = look.taxonId;
      const form = asset.key.split('/')[1] ?? 'leaf';
      const key = asset.key;
      let m = leafMeshes.get(key);
      // unit values in 16 bits (uv over the blade, random, autumn, colour): a leaf vertex in 36 bytes, not 48
      if (!m) leafMeshes.set(key, (m = { taxonId, asset, form, pos: new Grow(), uv: new Grow(Uint16Array), uv1: new Grow(Uint16Array), uv2: new Grow(), col: new Grow(Uint16Array), idx: new Grow(Uint32Array), n: 0, sizes: [] }));
      const pal = asset.palette;
      const Mx = new THREE.Matrix4();
      const v3 = new THREE.Vector3();
      for (const r of pool.records) {
        const s = t.leafDraw(r.leaf, day);
        if (!s.visible) continue;
        const grown = s.expansion;
        const lifeS = grown; // the data gives no falling share: a leaf is there until its day, then gone
        if (lifeS <= 1e-4) continue;
        const open = smoothstep(0.1, 0.9, grown);
        const card = cardOf(asset, r.variant);
        const breadth = r.a[3];
        const qx = r.a[16], qy = r.a[17], qz = r.a[18], qw = r.a[19];
        const radius = r.stem ? t.stemRadiusM(r.stem, r.pointIndex, day) : 0;
        const ox = r.outX * radius, oy = r.outY * radius, oz = r.outZ * radius;
        Mx.fromArray(r.m);
        const base = m.n * 6;
        for (let k = 0; k < 6; k++) {
          const [px, py, pz] = card.piv[k];
          let rx = card.verts[k][0] - px, ry = card.verts[k][1] - py, rz = card.verts[k][2] - pz;
          // the leaf program (shaders.ts): narrower while it unfolds, its own breadth, hanging a little until open
          rx *= mix(0.25, 1, open) * (1 + breadth);
          ry -= (1 - open) * Math.hypot(rx, rz) * 0.9;
          // the blade turned on its stalk as its hold has it (hortiTurn: v + 2 q x (q x v + w v))
          const cx1 = qy * rz - qz * ry + qw * rx, cy1 = qz * rx - qx * rz + qw * ry, cz1 = qx * ry - qy * rx + qw * rz;
          rx += 2 * (qy * cz1 - qz * cy1);
          ry += 2 * (qz * cx1 - qx * cz1);
          rz += 2 * (qx * cy1 - qy * cx1);
          v3.set((px + rx) * lifeS, (py + ry) * lifeS, (pz + rz) * lifeS).applyMatrix4(Mx);
          const x = v3.x + ox, y = v3.y + oy, z = v3.z + oz;
          m.pos.push(x, y, z);
          grow(x, y, z);
          m.uv.push(U16(card.uvs[k][0]), U16(1 - card.uvs[k][1]));
        }
        for (const i of CARD_TRIS) m.idx.push(base + i);
        // colour as the leaf program has it, from the taxon's palette: a leaf's own green between its two, the young
        // colour while it unfolds, autumn colour as it turns; times the leaf's own tone
        const vary = r.rank;
        const tone = r.c[0];
        let c = mix3(pal.greenA, pal.greenB, vary);
        c = mix3(c, pal.young, (1 - grown) * 0.85);
        c = mix3(c, mix3(pal.autumnA, pal.autumnB, vary * vary), s.colour);
        const ageYears = Math.max(0, day - r.leaf.bornDay) / 365.25;
        for (let k = 0; k < 6; k++) {
          m.col.push(U16(c[0] * tone), U16(c[1] * tone), U16(c[2] * tone), 65535);
          // stored with V flipped, as glTF does, so that Blender reads the values themselves
          m.uv1.push(U16(vary), U16(1 - s.colour));
          m.uv2.push(grown, 1 - ageYears);
        }
        m.n++;
        if (m.sizes.length < 50000) m.sizes.push(r.leaf.lengthM);
        perTaxon[taxonId].leaves++;
        if (grown < 1) perTaxon[taxonId].leavesYoung++;
        if (s.colour > 0) perTaxon[taxonId].leavesTurning++;
      }
    }
    const leafSummary = {};
    for (const m of leafMeshes.values()) {
      if (!m.n) continue;
      const nm = m.form === 'leaf' ? `leaves.${m.taxonId}` : `leaves.${m.taxonId}.${m.form}`;
      const card = cardOf(m.asset, 0);
      const sizes = m.sizes.sort((a, b) => a - b);
      leafSummary[nm] = { count: m.n, lengthM: { median: +sizes[sizes.length >> 1].toFixed(3), min: +sizes[0].toFixed(3), max: +sizes.at(-1).toFixed(3) }, cardWidthPerLength: +card.width.toFixed(3), bladeStartsAt: +card.blade0.toFixed(3), leaflets: card.pivots, holdsBlade: !!m.asset.hold };
      meshes.push({ name: nm, position: m.pos.done(), uv: m.uv.done(), uv1: m.uv1.done(), uv2: m.uv2.done(), color: m.col.done(), index: m.idx.done(), base: mix3(m.asset.palette.greenA, m.asset.palette.greenB, 0.5), roughness: m.asset.roughness, doubleSided: true, extras: { kind: 'leaves', taxonId: m.taxonId, form: m.form, uv0: 'as Blender reads it: over the blade, u across (0 left, 1 right), v from base (0) to tip (1)', uv1: 'as Blender reads it: x leaf random 0..1, y autumn colour 0..1', uv2: 'as Blender reads it: x unfolded 0..1, y years since its node was laid down', color: 'linear RGB from the taxon palette (green, young, autumn) times the leaf tone' } });
    }

    // ---- flowers -----------------------------------------------------------------------------------------------------
    for (const { asset, pool } of view.flowerPools) {
      const taxonId = asset.key.split('/')[0];
      const pos = new Grow(), nor = new Grow(), col = new Grow(), idx = new Grow(Uint32Array);
      let nverts = 0;
      const Mx = new THREE.Matrix4();
      const nm3 = new THREE.Matrix3();
      const v3 = new THREE.Vector3();
      for (const r of pool.records) {
        const s = t.flowerDraw(r.flower, day);
        if (!s.visible) continue;
        const tx = perTaxon[plantById.get(r.flower.plantId)?.taxonId ?? taxonId] ?? perTaxon[taxonId];
        if (!s.open) {
          tx.flowersInBud++;
          continue;
        }
        tx.flowersOpen++;
        const gk = `${asset.key}#${r.variant}`;
        let g = flowerGeo.get(gk);
        if (!g) flowerGeo.set(gk, (g = asset.make(r.variant, asset.lods - 1)));
        Mx.fromArray(r.m);
        nm3.getNormalMatrix(Mx);
        const P = g.attributes.position, N = g.attributes.normal, C = g.attributes.color;
        for (let i = 0; i < P.count; i++) {
          v3.fromBufferAttribute(P, i).applyMatrix4(Mx);
          pos.push(v3.x, v3.y, v3.z);
          grow(v3.x, v3.y, v3.z);
          if (N) {
            v3.fromBufferAttribute(N, i).applyMatrix3(nm3).normalize();
            nor.push(v3.x, v3.y, v3.z);
          }
          if (C) col.push(C.getX(i) * r.c[0], C.getY(i) * r.c[1], C.getZ(i) * r.c[2]);
          else col.push(...flowerColourOf(taxonInfo[taxonId]?.flowerDisplay));
        }
        if (g.index) for (let i = 0; i < g.index.count; i++) idx.push(nverts + g.index.getX(i));
        else for (let i = 0; i < P.count; i++) idx.push(nverts + i);
        nverts += P.count;
      }
      if (!nverts) continue;
      const form = asset.key.split('/')[1];
      meshes.push({ name: form && form !== 'flower' ? `flowers.${taxonId}.${form}` : `flowers.${taxonId}`, position: pos.done(), normal: nor.n ? nor.done() : undefined, color: col.done(), index: idx.done(), base: flowerColourOf(taxonInfo[taxonId]?.flowerDisplay), roughness: 0.6, doubleSided: true, extras: { kind: 'flowers', taxonId, color: "the flower model's own vertex colours (linear)" } });
    }
    for (const { pool } of view.fruitPools)
      for (const r of pool.records) {
        const s = t.fruitDraw(r.fruit, day);
        if (s.visible) {
          const tx = perTaxon[plantById.get(r.fruit.plantId)?.taxonId];
          if (tx) tx.fruit++;
        }
      }

    // ---- write -------------------------------------------------------------------------------------------------------
    const glbFile = join(outDir, `${name}.glb`);
    const bytes = writeGlb(glbFile, meshes, { day, date: iso, frame: 'glTF y up: (x, z, -y) of the contract frame (x east, y north, z up)' });
    for (const id of taxa) perTaxon[id].stemLengthM = +perTaxon[id].stemLengthM.toFixed(2);
    for (const id of taxa) perTaxon[id].maxRadiusMm = +perTaxon[id].maxRadiusMm.toFixed(1);
    const totals = Object.values(perTaxon).reduce((a, x) => ({ stems: a.stems + x.stems, stemLengthM: a.stemLengthM + x.stemLengthM, leaves: a.leaves + x.leaves, flowersOpen: a.flowersOpen + x.flowersOpen, flowersInBud: a.flowersInBud + x.flowersInBud, fruit: a.fruit + x.fruit }), { stems: 0, stemLengthM: 0, leaves: 0, flowersOpen: 0, flowersInBud: 0, fruit: 0 });
    totals.stemLengthM = +totals.stemLengthM.toFixed(1);
    const zUp = { min: [box.min[0], -box.max[2], box.min[1]], max: [box.max[0], -box.min[2], box.max[1]] };
    const suggest = Object.fromEntries(
      taxa.map((id) => {
        const look = lookFor(id);
        const leaf = Object.values(look.leaves)[0];
        return [id, { label: taxonInfo[id].label, bark: { young: look.wood.young, mature: look.wood.mature, old: look.wood.old, roughness: look.wood.roughness, woodyAfterDays: look.wood.woodyDays, oldAfterDays: look.wood.oldDays }, leaf: leaf ? { greenA: leaf.palette.greenA, greenB: leaf.palette.greenB, young: leaf.palette.young, autumnA: leaf.palette.autumnA, autumnB: leaf.palette.autumnB, roughness: leaf.roughness, translucency: leaf.translucency, undersidePaler: leaf.underside ?? null } : null, flower: { display: taxonInfo[id].flowerDisplay, colour: flowerColourOf(taxonInfo[id].flowerDisplay) }, leafHabit: taxonInfo[id].leafHabit }];
      }),
    );
    const sidecar = {
      file: relative(ROOT, glbFile).replaceAll('\\', '/'),
      growth: relative(ROOT, growthPath).replaceAll('\\', '/'),
      day,
      date: iso,
      start: data.start,
      frame: 'glTF, y up: (x, z, -y) of the contract frame (x east, y north, z up, metres). Blender glTF import gives back x east, y north, z up.',
      colours: 'linear RGB',
      totals,
      perTaxon,
      perPlant,
      leafMeshes: leafSummary,
      meshes: meshes.filter((m) => m.index.length).map((m) => ({ name: m.name, vertices: m.position.length / 3, triangles: m.index.length / 3 })),
      boundingBox: { glTF: box, zUp },
      bytes,
      suggestedMaterials: suggest,
      notes: [
        'Stems are the studio wood geometry (4 to 16 sides by girth) at the radius the contract gives for the day; bark furrows, wind and join swelling are left out.',
        'Leaves: one bent card (2 quads) per leaf that is out on the day, posed by PlantView; the card spans the blade of the taxon leaf model (its stalk is not drawn). Compound leaves (leaflets > 1) need a whole-leaf alpha.',
        `Leaves the studio does not draw because no turn keeps them clear of the timber: ${view.leavesHidden} over the whole run (they are left out here too).`,
        'Flowers: open inflorescences only, coarsest model, fully open; buds counted, not drawn. Fruit counted, not drawn. Tendrils and rootlets not drawn.',
      ],
    };
    writeFileSync(join(outDir, `${name}.json`), JSON.stringify(sidecar, null, 1));
    log(`${name} (${iso}): ${totals.stems} stems ${totals.stemLengthM} m, ${totals.leaves} leaves, ${totals.flowersOpen} flowers open (${totals.flowersInBud} in bud) -> ${(bytes / 2 ** 20).toFixed(1)} MB`);
  }
  log(`done in ${((Date.now() - t0) / 1000).toFixed(1)} s, peak ${(peakRss / 2 ** 30).toFixed(2)} GB resident`);
} catch (e) {
  console.error(e);
  exitCode = 1;
} finally {
  release();
}
process.exit(exitCode);
