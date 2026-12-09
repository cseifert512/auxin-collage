// Reads back the glbs export_growth.mjs wrote and sets them against the building they were grown on.
//
//   node collage/cine/check_glb.mjs [collage/out/cine/growth/day-0136.glb ...]
//
// For each: meshes, vertices and triangles, and the plants' extent in the snapshot's frame (z up), beside the extent
// of the timber's centre lines (releases/<snapshot>/centrelines.json) and of bower.glb itself; then how far the
// stems lie from the nearest centre line or training line (a stem on the timber is about half a member's depth
// off its centre line), and where each plant's lowest stem point is against its bed (stations in the converted
// description the run was grown on).
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join, resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..');
const files = process.argv.slice(2).length ? process.argv.slice(2).map((f) => resolve(f)) : readdirSync(join(ROOT, 'collage/out/cine/growth')).filter((f) => f.endsWith('.glb')).map((f) => join(ROOT, 'collage/out/cine/growth', f));

function readGlb(file) {
  const b = readFileSync(file);
  if (b.readUInt32LE(0) !== 0x46546c67) throw new Error(`${file} is not a glb`);
  const jl = b.readUInt32LE(12);
  const json = JSON.parse(b.subarray(20, 20 + jl).toString('utf8'));
  const binStart = 20 + jl + 8;
  const bin = b.subarray(binStart, binStart + b.readUInt32LE(20 + jl));
  const read = (i) => {
    const a = json.accessors[i];
    const v = json.bufferViews[a.bufferView];
    const n = { SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4 }[a.type] * a.count;
    const off = bin.byteOffset + v.byteOffset + (a.byteOffset ?? 0);
    const ab = bin.buffer.slice(off, off + n * 4);
    return a.componentType === 5125 ? new Uint32Array(ab) : new Float32Array(ab);
  };
  return { json, read };
}

const zUp = (x, y, z) => [x, -z, y];
const ext = () => ({ min: [Infinity, Infinity, Infinity], max: [-Infinity, -Infinity, -Infinity] });
const add = (e, p) => {
  for (let i = 0; i < 3; i++) {
    e.min[i] = Math.min(e.min[i], p[i]);
    e.max[i] = Math.max(e.max[i], p[i]);
  }
};
const fmt = (e) => `x ${e.min[0].toFixed(2)}..${e.max[0].toFixed(2)}  y ${e.min[1].toFixed(2)}..${e.max[1].toFixed(2)}  z ${e.min[2].toFixed(2)}..${e.max[2].toFixed(2)}`;

// the building: centre lines, and bower.glb's own vertices (glTF y up, turned to z up)
const snapshot = 'six-bay-meadow-v2';
const cl = JSON.parse(readFileSync(join(ROOT, 'releases', snapshot, 'centrelines.json'), 'utf8')).members;
const clExt = ext();
const segs = [];
for (const m of cl) {
  const pts = m.points_m;
  for (const p of pts) add(clExt, p);
  for (let i = 1; i < pts.length; i++) segs.push([pts[i - 1], pts[i], m.depth_m ?? 0.2]);
}
const described = JSON.parse(readFileSync(join(ROOT, 'drawings-in-code/scenes', snapshot, 'bower-place.json'), 'utf8'));
for (const c of described.cables ?? []) for (let i = 1; i < c.points.length; i++) segs.push([c.points[i - 1], c.points[i], 0]);
const bower = readGlb(join(ROOT, 'releases', snapshot, 'bower.glb'));
const bowerExt = ext();
for (const mesh of bower.json.meshes)
  for (const prim of mesh.primitives) {
    const a = bower.json.accessors[prim.attributes.POSITION];
    if (a.min && a.max) {
      add(bowerExt, zUp(a.min[0], a.min[1], a.max[2]));
      add(bowerExt, zUp(a.max[0], a.max[1], a.min[2]));
    }
  }
const nodesWithTransforms = bower.json.nodes.filter((n) => n.matrix || n.translation || n.rotation || n.scale).length;
console.log(`centre lines (z up):   ${fmt(clExt)}`);
console.log(`bower.glb (z up):      ${fmt(bowerExt)}  (accessor bounds; ${nodesWithTransforms} of ${bower.json.nodes.length} nodes carry a transform)`);

// a coarse grid of the segments, for nearest distance
const CELL = 0.5;
const grid = new Map();
const keyOf = (x, y, z) => `${Math.floor(x / CELL)},${Math.floor(y / CELL)},${Math.floor(z / CELL)}`;
for (const s of segs) {
  const [a, b] = s;
  const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]) / (CELL / 2)) + 1;
  const seen = new Set();
  for (let k = 0; k <= n; k++) {
    const f = k / n;
    const key = keyOf(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f);
    if (seen.has(key)) continue;
    seen.add(key);
    if (!grid.has(key)) grid.set(key, []);
    grid.get(key).push(s);
  }
}
function nearest(p) {
  let best = Infinity;
  const [cx, cy, cz] = [Math.floor(p[0] / CELL), Math.floor(p[1] / CELL), Math.floor(p[2] / CELL)];
  for (let i = -1; i <= 1; i++)
    for (let j = -1; j <= 1; j++)
      for (let k = -1; k <= 1; k++)
        for (const [a, b] of grid.get(`${cx + i},${cy + j},${cz + k}`) ?? []) {
          const ab = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
          const l2 = ab[0] ** 2 + ab[1] ** 2 + ab[2] ** 2;
          const f = l2 > 0 ? Math.max(0, Math.min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1] + (p[2] - a[2]) * ab[2]) / l2)) : 0;
          best = Math.min(best, Math.hypot(a[0] + ab[0] * f - p[0], a[1] + ab[1] * f - p[1], a[2] + ab[2] * f - p[2]));
        }
  return best;
}

for (const file of files) {
  const { json, read } = readGlb(file);
  let verts = 0, tris = 0;
  const all = ext();
  const kinds = {};
  const dist = [];
  for (const mesh of json.meshes) {
    const prim = mesh.primitives[0];
    const P = read(prim.attributes.POSITION);
    const n = P.length / 3;
    verts += n;
    tris += json.accessors[prim.indices].count / 3;
    const kind = mesh.name.split('.')[0];
    kinds[kind] = kinds[kind] ?? { meshes: 0, vertices: 0 };
    kinds[kind].meshes++;
    kinds[kind].vertices += n;
    for (let i = 0; i < n; i++) {
      const p = zUp(P[3 * i], P[3 * i + 1], P[3 * i + 2]);
      add(all, p);
      if (kind === 'stems' && i % 7 === 0) dist.push(nearest(p));
    }
  }
  dist.sort((a, b) => a - b);
  const q = (f) => (dist.length ? dist[Math.min(dist.length - 1, Math.floor(f * dist.length))].toFixed(3) : '-');
  const over = (d) => (dist.length ? ((100 * dist.filter((x) => x > d).length) / dist.length).toFixed(1) : '-');
  console.log(`\n${relative(ROOT, file)}: ${json.meshes.length} meshes, ${verts} vertices, ${tris} triangles`);
  for (const [k, v] of Object.entries(kinds)) console.log(`  ${k}: ${v.meshes} meshes, ${v.vertices} vertices`);
  console.log(`  plants (z up):       ${fmt(all)}`);
  console.log(`  stem vertices to the nearest centre line or training line, m: median ${q(0.5)}, 90% ${q(0.9)}, 99% ${q(0.99)}; beyond 0.3 m ${over(0.3)}%, beyond 1 m ${over(1)}%`);
}
