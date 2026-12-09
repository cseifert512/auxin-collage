// The place round the Bower, drawn in the studio's own hand (?place): the ground as a wash that fades to the
// horizon, a meadow of grass and flowers kept off the paths through the arches and the floor under the crown, the
// site's own trees and walls (bower-place.json's site.obstructions), a far tree line, and a pale sky.
//
// Two places that are not the site, for films that say so (?place=water, ?place=clouds): the Bower standing in a
// still, shallow lake that runs to the horizon, mirrored in it (a true reflection, drawn from below the water's
// surface each frame, softened and broken by fine ripples); or on a rounded green hilltop above a sea of cloud with
// far peaks. Neither is a claim about where a Bower stands.
//
// Nothing here is a measurement of the plants. The site's trees and walls stand where the site says, as tall as it
// says, with crowns as wide as it says; how a tree branches, where a tuft of grass grows and which flower it has are
// drawn, seeded so every frame of a film draws the same ones. Off by default: without ?place nothing here is loaded.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { Reflector } from 'three/addons/objects/Reflector.js';

type Obstruction = { id: string; kind: string; at?: number[]; heightM: number; crownRadiusM?: number; from?: number[]; to?: number[] };
type Site = { obstructions?: Obstruction[] };
type Paper = { scene: THREE.Scene; sun: THREE.DirectionalLight; renderer: THREE.WebGLRenderer; shadeChanged(): void };

const INK = 0x33261b;
const SKY_R = 240;

/** A seeded random number from 0 to 1, the same every time it is asked in the same order. */
function seeded(seed: number): () => number {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = s;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Smooth value noise in the plane, about one feature every `scale` metres; 0 to 1. */
function noise2(seed: number) {
  const hash = (i: number, j: number) => {
    let h = (i * 374761393 + j * 668265263 + seed * 2147483647) | 0;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  };
  return (x: number, y: number, scale: number) => {
    const u = x / scale;
    const v = y / scale;
    const i = Math.floor(u);
    const j = Math.floor(v);
    const fu = u - i;
    const fv = v - j;
    const su = fu * fu * (3 - 2 * fu);
    const sv = fv * fv * (3 - 2 * fv);
    const a = hash(i, j) + (hash(i + 1, j) - hash(i, j)) * su;
    const b = hash(i, j + 1) + (hash(i + 1, j + 1) - hash(i, j + 1)) * su;
    return a + (b - a) * sv;
  };
}

/** An ink outline round a solid, drawn as its back faces pushed out a little: the line the timber has. */
function outlined(mesh: THREE.Mesh, widthM: number): THREE.Group {
  const hull = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
  hull.onBeforeCompile = (shader) => {
    shader.vertexShader = shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>\n  transformed += normalize( objectNormal ) * ${widthM.toFixed(4)};`);
  };
  hull.customProgramCacheKey = () => `place-hull-${widthM}`;
  const line = new THREE.Mesh(mesh.geometry, hull);
  mesh.updateMatrix();
  line.matrixAutoUpdate = false;
  line.matrix.copy(mesh.matrix);
  const group = new THREE.Group();
  group.add(mesh, line);
  return group;
}

/** A leaf as the climbers' leaves are drawn: an ovate blade carrying the viewer's vein texture. */
function leafGeometry(): THREE.BufferGeometry {
  const shape = new THREE.Shape();
  const n = 14;
  for (let i = 0; i <= n; i++) {
    const t = i / n;
    const w = 0.5 * Math.sin(Math.PI * t) ** 0.8 * (1 - 0.35 * t);
    const p = [w, t];
    if (i === 0) shape.moveTo(p[0]!, p[1]!);
    else shape.lineTo(p[0]!, p[1]!);
  }
  for (let i = n - 1; i > 0; i--) {
    const t = i / n;
    shape.lineTo(-0.5 * Math.sin(Math.PI * t) ** 0.8 * (1 - 0.35 * t), t);
  }
  const g = new THREE.ShapeGeometry(shape);
  const uv = g.getAttribute('uv') as THREE.BufferAttribute;
  const pos = g.getAttribute('position') as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) + 0.5, pos.getY(i));
  // a slight fold along the midrib, so a leaf is not a flat card in the light
  for (let i = 0; i < pos.count; i++) pos.setZ(i, Math.abs(pos.getX(i)) * 0.35);
  g.computeVertexNormals();
  return g;
}

/** One tuft of grass: blades as tapered curved strips, dark at the root and pale at the tip. */
function tuftGeometry(rand: () => number, blades: number, flowerStem: boolean): THREE.BufferGeometry {
  const pos: number[] = [];
  const col: number[] = [];
  const idx: number[] = [];
  const root = new THREE.Color(0x56683a);
  const tips = [new THREE.Color(0xb7b77a), new THREE.Color(0xcbc08a), new THREE.Color(0x9fab64), new THREE.Color(0xd6c99a), new THREE.Color(0x8e9e58)];
  const segs = 3;
  const c = new THREE.Color();
  for (let b = 0; b < blades + (flowerStem ? 1 : 0); b++) {
    const stem = flowerStem && b === blades;
    const h = stem ? 1 : 0.35 + 0.65 * rand() ** 0.7;
    const lean = stem ? 0.08 : 0.2 + 0.6 * rand();
    const turn = rand() * Math.PI * 2;
    const ox = (rand() - 0.5) * 0.3;
    const oz = (rand() - 0.5) * 0.3;
    const w = stem ? 0.004 : 0.0035 + 0.005 * rand();
    const tip = tips[Math.floor(rand() * tips.length)]!;
    const dx = Math.cos(turn);
    const dz = Math.sin(turn);
    const base = pos.length / 3;
    for (let s = 0; s <= segs; s++) {
      const t = s / segs;
      const bend = lean * t * t * h;
      const x = ox + dx * bend;
      const z = oz + dz * bend;
      const y = h * t * (1 - 0.25 * lean * t);
      const half = w * (1 - t * 0.92);
      pos.push(x - dz * half, y, z + dx * half, x + dz * half, y, z - dx * half);
      c.copy(root).lerp(stem ? new THREE.Color(0x5d6e35) : tip, Math.pow(t, 0.8));
      col.push(c.r, c.g, c.b, c.r, c.g, c.b);
      if (s > 0) {
        const a = base + (s - 1) * 2;
        idx.push(a, a + 1, a + 2, a + 1, a + 3, a + 2);
      }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  g.setIndex(idx);
  g.computeVertexNormals();
  // grass is lit as if from above whichever way a blade faces, as a painter would light a meadow
  const nrm = g.getAttribute('normal') as THREE.BufferAttribute;
  for (let i = 0; i < nrm.count; i++) {
    const v = new THREE.Vector3(nrm.getX(i), nrm.getY(i), nrm.getZ(i));
    v.y = Math.abs(v.y) + 1.2;
    v.normalize();
    nrm.setXYZ(i, v.x, v.y, v.z);
  }
  return g;
}

/** A flower head: a few petals round a centre, facing up and a little out. */
function flowerGeometry(petals: number, petalL: number): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  for (let i = 0; i < petals; i++) {
    const p = new THREE.CircleGeometry(1, 8);
    p.scale(petalL * 0.5, petalL * 0.22, 1);
    p.translate(petalL * 0.5, 0, 0);
    p.rotateZ((i / petals) * Math.PI * 2);
    parts.push(p);
  }
  const g = mergeGeometries(parts.map((p) => p.toNonIndexed()));
  g.rotateX(-Math.PI / 2 + 0.35);
  return g;
}

type Segment = { a: THREE.Vector3; b: THREE.Vector3; ra: number; rb: number; tip: boolean };

/**
 * A tree: a trunk to a fork, a few limbs from it, and from each limb branches to the clusters of leaves that make
 * the crown (points on the shell of the crown the site gives it), so the leaves hang from wood that reaches them.
 */
function branches(rand: () => number, heightM: number, crownR: number): { segs: Segment[]; clusters: THREE.Vector3[] } {
  const segs: Segment[] = [];
  const rv = Math.min(crownR * 0.85, heightM * 0.42);
  const cy = heightM - rv;
  const forkY = Math.max(1.6, cy - rv * (0.45 + 0.25 * rand()));
  const r0 = 0.05 + 0.02 * heightM;
  const fork = new THREE.Vector3((rand() - 0.5) * 0.5, forkY, (rand() - 0.5) * 0.5);
  let prev = new THREE.Vector3(0, -0.3, 0);
  for (let i = 1; i <= 3; i++) {
    const t = i / 3;
    const p = new THREE.Vector3(fork.x * t * t + (rand() - 0.5) * 0.1, forkY * t, fork.z * t * t + (rand() - 0.5) * 0.1);
    segs.push({ a: prev, b: p, ra: r0 * (1.25 - 0.3 * (t - 1 / 3)), rb: r0 * (1.25 - 0.3 * t), tip: false });
    prev = p;
  }
  const n = Math.round(12 + crownR * 4);
  const clusters: THREE.Vector3[] = [];
  for (let i = 0; i < n; i++) {
    const a = rand() * Math.PI * 2;
    const y = -0.45 + 1.4 * rand() ** 0.8;               // fewer underneath
    const k = Math.sqrt(Math.max(0, 1 - Math.min(1, y * y)));
    const f = 0.6 + 0.4 * rand();
    clusters.push(new THREE.Vector3(Math.cos(a) * k * crownR * f, cy + Math.min(1, y) * rv * f, Math.sin(a) * k * crownR * f));
  }
  const limbs = 3 + Math.floor(rand() * 3);
  const limbEnds: THREE.Vector3[] = [];
  for (let l = 0; l < limbs; l++) {
    const a = (l / limbs) * Math.PI * 2 + rand() * 0.8;
    const end = new THREE.Vector3(Math.cos(a) * crownR * 0.42, cy - rv * 0.05 + rand() * rv * 0.3, Math.sin(a) * crownR * 0.42);
    limbEnds.push(end);
    const mid = fork.clone().lerp(end, 0.5).add(new THREE.Vector3(0, rv * 0.12, 0));
    segs.push({ a: fork, b: mid, ra: r0 * 0.75, rb: r0 * 0.6, tip: false }, { a: mid, b: end, ra: r0 * 0.6, rb: r0 * 0.45, tip: false });
  }
  for (const c of clusters) {
    const end = limbEnds.reduce((best, e) => (e.distanceTo(c) < best.distanceTo(c) ? e : best));
    const mid = end.clone().lerp(c, 0.5).add(new THREE.Vector3((rand() - 0.5) * 0.4, 0.15 + rand() * 0.3, (rand() - 0.5) * 0.4));
    segs.push({ a: end, b: mid, ra: r0 * 0.3, rb: r0 * 0.2, tip: false }, { a: mid, b: c, ra: r0 * 0.2, rb: 0.012, tip: true });
  }
  return { segs, clusters };
}

function tubes(segments: Segment[], sides: number): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [];
  const up = new THREE.Vector3(0, 1, 0);
  for (const s of segments) {
    const d = s.b.clone().sub(s.a);
    const len = d.length();
    const g = new THREE.CylinderGeometry(s.rb, s.ra, len * 1.04, sides, 1, true);
    g.translate(0, len / 2, 0);
    g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(up, d.normalize()));
    g.translate(s.a.x, s.a.y, s.a.z);
    parts.push(g);
  }
  return mergeGeometries(parts);
}

export type Setting = 'meadow' | 'water' | 'clouds';

export function drawPlace(paper: Paper, described: { site?: Site; stations?: { position: number[] }[] }, leafTex: THREE.Texture, setting: Setting = 'meadow') {
  const group = new THREE.Group();
  group.name = 'place';
  const site = described.site ?? {};
  const rand = seeded(9173);
  const fbm = noise2(31);

  // ---- the ground: a plane through the beds (the site falls a little, east to west), as the Bower stands on it ----
  const st = (described.stations ?? []).map((s) => s.position);
  let ga = 0;
  let gb = 0;
  let gc = 0;
  if (st.length >= 3) {
    // least squares z = a + b x + c y
    let sx = 0, sy = 0, sz = 0, sxx = 0, syy = 0, sxy = 0, sxz = 0, syz = 0;
    for (const [x, y, z] of st as [number, number, number][]) {
      sx += x; sy += y; sz += z; sxx += x * x; syy += y * y; sxy += x * y; sxz += x * z; syz += y * z;
    }
    const n = st.length;
    const m = new THREE.Matrix3().set(n, sx, sy, sx, sxx, sxy, sy, sxy, syy).invert();
    const v = new THREE.Vector3(sz, sxz, syz).applyMatrix3(m);
    [ga, gb, gc] = [v.x, v.y, v.z];
  }
  // heights in three.js axes: plan (x, y) is three (x, -z)
  const plane = (x: number, z: number) => ga + gb * x - gc * z;
  const hill = (x: number, z: number) => {
    const r = Math.hypot(x, z);
    return plane(x, z) - (r > 10 ? 0.03 * (r - 10) ** 2 : 0);
  };
  const heightAt = setting === 'clouds' ? hill : plane;
  const meadow = setting !== 'water';
  const site_ = setting === 'meadow';
  const mown = (x: number, z: number) => {
    const px = x;
    const py = -z;
    if (Math.hypot(px, py) < 6.4) return true;
    for (const deg of [-90, -30, 30, 90, 150, 210]) {
      const t = THREE.MathUtils.degToRad(deg);
      const along = px * Math.cos(t) + py * Math.sin(t);
      const across = Math.abs(-px * Math.sin(t) + py * Math.cos(t));
      if (along > 4 && along < 9.5 && across < 1.4 + (along - 4) * 0.08) return true;
    }
    return false;
  };

  const near = new THREE.Color(0xcfcd98);
  const meadowDark = new THREE.Color(0xb3b47c);
  const path = new THREE.Color(0xe2dab6);
  const horizon = new THREE.Color(0xefebdf);
  // on the hill, a disc with rings enough to bend round its shoulders
  const gGeo = setting === 'clouds' ? new THREE.RingGeometry(0.01, 52, 160, 90) : new THREE.PlaneGeometry(2 * SKY_R, 2 * SKY_R, 300, 300);
  gGeo.rotateX(-Math.PI / 2);
  const gp = gGeo.getAttribute('position') as THREE.BufferAttribute;
  const gcol: number[] = [];
  const c = new THREE.Color();
  for (let i = 0; i < gp.count; i++) {
    const x = gp.getX(i);
    const z = gp.getZ(i);
    gp.setY(i, heightAt(x, z) - 0.01);
    const r = Math.hypot(x, z);
    c.copy(near).lerp(meadowDark, THREE.MathUtils.smoothstep(fbm(x, z, 9), 0.35, 0.75));
    if (mown(x, z)) c.lerp(path, 0.75);
    c.lerp(horizon, THREE.MathUtils.smoothstep(r, 35, 200));
    if (setting === 'clouds') c.lerp(new THREE.Color(0x9fae74), THREE.MathUtils.smoothstep(r, 14, 45));
    gcol.push(c.r, c.g, c.b);
  }
  gGeo.setAttribute('color', new THREE.Float32BufferAttribute(gcol, 3));
  gGeo.computeVertexNormals();
  const groundMat = new THREE.MeshLambertMaterial({ vertexColors: true });
  // shade on the ground is a thin wash, not a hole: some of the ground's own colour is kept in it
  groundMat.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n  totalEmissiveRadiance += diffuseColor.rgb * 0.32;');
  };
  groundMat.customProgramCacheKey = () => 'place-ground';
  const ground = new THREE.Mesh(gGeo, groundMat);
  ground.receiveShadow = true;
  ground.name = 'place-ground';
  if (meadow) group.add(ground);

  // ---- the meadow ----------------------------------------------------------------------------------------------
  const variants = Array.from({ length: 6 }, (_, i) => tuftGeometry(seeded(500 + i), 16 + (i % 3) * 4, i >= 4));
  const grassMat = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide, roughness: 0.92, metalness: 0 });
  grassMat.customProgramCacheKey = () => 'place-grass';
  const spots: { x: number; z: number; s: number; r: number; v: number }[] = [];
  const m4 = new THREE.Matrix4();
  const q = new THREE.Quaternion();
  const e = new THREE.Euler();
  const scatter = (r0: number, r1: number, perM2: number, size: number) => {
    const count = Math.round(Math.PI * (r1 * r1 - r0 * r0) * perM2);
    for (let i = 0; i < count; i++) {
      const r = Math.sqrt(r0 * r0 + rand() * (r1 * r1 - r0 * r0));
      const a = rand() * Math.PI * 2;
      const x = r * Math.cos(a);
      const z = r * Math.sin(a);
      if (mown(x, z)) continue;
      // patches where the grass is thinner and lower, so the meadow is not a carpet
      const patch = fbm(x + 50, z, 6);
      if (rand() > 0.35 + 0.65 * patch) continue;
      spots.push({ x, z, s: size * (0.75 + 0.5 * rand()) * (0.7 + 0.5 * patch), r: rand() * Math.PI * 2, v: Math.floor(rand() * variants.length) });
    }
  };
  if (setting === 'meadow') {
    scatter(6.2, 26, 11, 1);
    scatter(26, 60, 2.2, 1.2);
    scatter(60, 120, 0.3, 1.5);
  } else if (setting === 'clouds') {
    scatter(6.2, 24, 11, 1);
    scatter(24, 45, 2.5, 1.2);
  }
  {
    const shortGeo = tuftGeometry(seeded(611), 14, false);
    const shortSpots: THREE.Matrix4[] = [];
    for (let i = 0; i < (meadow ? 9000 : 0); i++) {
      const x = (rand() - 0.5) * 24;
      const z = (rand() - 0.5) * 24;
      if (!mown(x, z)) continue;
      q.setFromEuler(e.set(0, rand() * Math.PI * 2, 0));
      const sz = 0.7 + 0.6 * rand();
      shortSpots.push(new THREE.Matrix4().compose(new THREE.Vector3(x, heightAt(x, z), z), q, new THREE.Vector3(sz, 0.12 * sz, sz)));
    }
    const mesh = new THREE.InstancedMesh(shortGeo, grassMat, shortSpots.length);
    shortSpots.forEach((m, i) => mesh.setMatrixAt(i, m));
    mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    group.add(mesh);
  }
  const flowersAt: { p: THREE.Vector3; s: number; kind: number }[] = [];
  for (let v = 0; v < variants.length; v++) {
    const mine = spots.filter((s) => s.v === v);
    const mesh = new THREE.InstancedMesh(variants[v]!, grassMat, mine.length);
    mine.forEach((s, i) => {
      e.set((rand() - 0.5) * 0.15, s.r, (rand() - 0.5) * 0.15);
      q.setFromEuler(e);
      const h = 0.95 * s.s;
      m4.compose(new THREE.Vector3(s.x, heightAt(s.x, s.z), s.z), q, new THREE.Vector3(s.s, h, s.s));
      mesh.setMatrixAt(i, m4);
      if (v >= 4) flowersAt.push({ p: new THREE.Vector3(s.x, heightAt(s.x, s.z) + h * 0.985, s.z), s: s.s, kind: Math.floor(rand() * 100) });
    });
    mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    mesh.name = 'place-grass';
    group.add(mesh);
  }
  // meadow flowers: ox-eye daisy, buttercup, knapweed, field scabious, a few poppies
  const kinds = [
    { geo: flowerGeometry(13, 0.05), colour: 0xf4f1e6, share: 34 },
    { geo: flowerGeometry(5, 0.022), colour: 0xe8c43a, share: 30 },
    { geo: flowerGeometry(16, 0.03), colour: 0x8a4f9a, share: 18 },
    { geo: flowerGeometry(10, 0.035), colour: 0x9a8fd0, share: 12 },
    { geo: flowerGeometry(4, 0.04), colour: 0xc8402c, share: 6 },
  ];
  let from = 0;
  for (const k of kinds) {
    const mine = flowersAt.filter((f) => f.kind >= from && f.kind < from + k.share);
    from += k.share;
    const mat = new THREE.MeshStandardMaterial({ color: k.colour, side: THREE.DoubleSide, roughness: 0.8 });
    const mesh = new THREE.InstancedMesh(k.geo, mat, mine.length);
    mine.forEach((f, i) => {
      q.setFromEuler(e.set(0, rand() * Math.PI * 2, 0));
      m4.compose(f.p, q, new THREE.Vector3(f.s, f.s, f.s));
      mesh.setMatrixAt(i, m4);
    });
    mesh.frustumCulled = false;
    mesh.name = 'place-flowers';
    group.add(mesh);
  }

  // ---- trees: the site's, and a far line of them --------------------------------------------------------------------
  const bark = new THREE.MeshStandardMaterial({ color: 0x7b6d5c, roughness: 0.95 });
  bark.customProgramCacheKey = () => 'place-bark';
  const leafGeo = leafGeometry();
  const leafMat = new THREE.MeshStandardMaterial({ map: leafTex, side: THREE.DoubleSide, roughness: 0.75, metalness: 0 });
  leafMat.customProgramCacheKey = () => 'place-leaf';
  const greens = [0x4d6a2c, 0x5b7a33, 0x6b8a3d, 0x3e5a28, 0x768f45].map((h) => new THREE.Color(h));
  const leafSpots: { m: THREE.Matrix4; c: THREE.Color }[] = [];
  const tree = (x: number, z: number, heightM: number, crownR: number, seed: number, leaves: number, leafM: number, sides: number, outline: number) => {
    const r = seeded(seed);
    const { segs, clusters } = branches(r, heightM, crownR);
    const geo = tubes(segs, sides);
    const mesh = new THREE.Mesh(geo, bark);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    const g = outline > 0 ? outlined(mesh, outline) : (() => { const w = new THREE.Group(); w.add(mesh); return w; })();
    g.position.set(x, heightAt(x, z), z);
    g.rotation.y = r() * Math.PI * 2;
    g.updateMatrixWorld(true);
    group.add(g);
    // leaves round the ends of the limbs, in loose clusters, lighter on top where the sun falls
    const top = Math.max(...clusters.map((c) => c.y)) + crownR * 0.3;
    const shade = clusters.map(() => 0.85 + 0.3 * r());
    const gauss = () => (r() + r() + r() - 1.5) / 1.5;
    for (let i = 0; i < leaves; i++) {
      const ci = Math.floor(r() * clusters.length);
      const at = clusters[ci]!.clone();
      const spread = crownR * (0.2 + 0.12 * r());
      at.add(new THREE.Vector3(gauss() * spread, gauss() * spread * 0.7, gauss() * spread));
      const world = at.clone().applyMatrix4(g.matrixWorld);
      q.setFromEuler(e.set(r() * Math.PI * 2, r() * Math.PI * 2, r() * Math.PI * 2));
      const sz = leafM * (0.7 + 0.6 * r());
      const col = greens[Math.floor(r() * greens.length)]!.clone();
      col.multiplyScalar(shade[ci]! * (0.7 + 0.5 * THREE.MathUtils.clamp(at.y / top, 0, 1)));
      leafSpots.push({ m: new THREE.Matrix4().compose(world, q, new THREE.Vector3(sz * 0.62, sz, sz)), c: col });
    }
  };
  for (const o of site_ ? (site.obstructions ?? []) : []) {
    if (o.kind === 'tree' && o.at) tree(o.at[0]!, -o.at[1]!, o.heightM, o.crownRadiusM ?? o.heightM * 0.4, 1000 + leafSpots.length, 6500, 0.42, 7, 0.02);
  }
  // beyond the site, a line of trees all round, so no camera sees an empty horizon
  const far = seeded(77);
  for (let i = 0; i < (site_ ? 64 : 0); i++) {
    const a = (i / 64) * Math.PI * 2 + far() * 0.06;
    const r = 105 + far() * 45;
    const h = 9 + far() * 8;
    tree(r * Math.cos(a), r * Math.sin(a), h, h * (0.42 + 0.12 * far()), 3000 + i, 1600, 1.1, 5, 0);
  }
  const leavesMesh = new THREE.InstancedMesh(leafGeo, leafMat, Math.max(1, leafSpots.length));
  if (!leafSpots.length) leavesMesh.count = 0;
  leafSpots.forEach((l, i) => {
    leavesMesh.setMatrixAt(i, l.m);
    leavesMesh.setColorAt(i, l.c);
  });
  leavesMesh.castShadow = true;
  leavesMesh.receiveShadow = true;
  leavesMesh.frustumCulled = false;
  leavesMesh.name = 'place-leaves';
  group.add(leavesMesh);

  // ---- walls: low blocks with a coping along the top ----------------------------------------------------------------
  const stone = new THREE.MeshStandardMaterial({ color: 0xcdbfa6, roughness: 0.95 });
  const coping = new THREE.MeshStandardMaterial({ color: 0xa99a82, roughness: 0.9 });
  for (const o of site_ ? (site.obstructions ?? []) : []) {
    if (o.kind !== 'wall' || !o.from || !o.to) continue;
    const a = new THREE.Vector3(o.from[0], 0, -o.from[1]!);
    const b = new THREE.Vector3(o.to[0], 0, -o.to[1]!);
    const len = a.distanceTo(b);
    const mid = a.clone().add(b).multiplyScalar(0.5);
    const turn = Math.atan2(-(b.z - a.z), b.x - a.x);
    const y0 = heightAt(mid.x, mid.z);
    const body = new THREE.Mesh(new THREE.BoxGeometry(len, o.heightM, 0.34), stone);
    body.position.set(mid.x, y0 + o.heightM / 2 - 0.2, mid.z);
    const cap = new THREE.Mesh(new THREE.BoxGeometry(len + 0.1, 0.09, 0.46), coping);
    cap.position.set(mid.x, y0 + o.heightM - 0.2 + 0.045, mid.z);
    for (const m of [body, cap]) {
      m.rotation.y = turn;
      m.castShadow = m.receiveShadow = true;
      m.updateMatrix();
      group.add(outlined(m, 0.02));
    }
  }

  // ---- the sky: a pale wash, lightest at the horizon; over the water a dusk, warm low and deeper above -----------
  const skyTop = new THREE.Color(setting === 'water' ? 0x93a7c4 : 0xd5e0e3);
  const skyLow = new THREE.Color(setting === 'water' ? 0xf4d6b8 : 0xf3f0e7);
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide,
    depthWrite: true,
    uniforms: { uTop: { value: skyTop.clone() }, uLow: { value: skyLow.clone() } },
    vertexShader: 'varying vec3 vDir;\nvoid main() {\n  vDir = normalize( position );\n  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );\n}',
    fragmentShader:
      'uniform vec3 uTop;\nuniform vec3 uLow;\nvarying vec3 vDir;\nvoid main() {\n  float h = clamp( vDir.y, 0.0, 1.0 );\n  gl_FragColor = vec4( mix( uLow, uTop, pow( h, 0.55 ) ), 1.0 );\n  #include <colorspace_fragment>\n}',
  });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(SKY_R, 48, 24), skyMat);
  sky.name = 'place-sky';
  sky.frustumCulled = false;
  group.add(sky);

  // ---- still water to the horizon, the Bower standing in it ---------------------------------------------------------
  if (setting === 'water') {
    const size = paper.renderer.getSize(new THREE.Vector2()).multiplyScalar(paper.renderer.getPixelRatio());
    const shader = {
      name: 'PlaceWater',
      uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null }, uTint: { value: new THREE.Color(0xc9c2bd) }, uTop: { value: skyTop.clone() }, uLow: { value: skyLow.clone() } },
      vertexShader: [
        'uniform mat4 textureMatrix;',
        'varying vec4 vUv;',
        'varying vec3 vWorld;',
        '#include <common>',
        '#include <logdepthbuf_pars_vertex>',
        'void main() {',
        '  vUv = textureMatrix * vec4( position, 1.0 );',
        '  vWorld = ( modelMatrix * vec4( position, 1.0 ) ).xyz;',
        '  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );',
        '  #include <logdepthbuf_vertex>',
        '}',
      ].join('\n'),
      fragmentShader: [
        'uniform vec3 color;',
        'uniform vec3 uTint;',
        'uniform vec3 uTop;',
        'uniform vec3 uLow;',
        'uniform sampler2D tDiffuse;',
        'varying vec4 vUv;',
        'varying vec3 vWorld;',
        '#include <logdepthbuf_pars_fragment>',
        'void main() {',
        '  #include <logdepthbuf_fragment>',
        '  vec2 w = vWorld.xz;',
        // fine ripples, finer and fainter with distance so the far water is glass
        '  float dist = length( vWorld.xz - cameraPosition.xz );',
        '  float far = smoothstep( 4.0, 24.0, dist );',
        '  vec2 n = vec2( sin( w.x * 2.3 + w.y * 0.7 ) + 0.6 * sin( w.y * 5.1 - w.x * 1.3 ) + 0.3 * sin( w.x * 11.0 + w.y * 7.0 ),',
        '                 cos( w.y * 1.9 + w.x * 0.9 ) + 0.5 * cos( w.x * 4.3 + w.y * 1.1 ) + 0.3 * cos( w.y * 9.0 - w.x * 6.0 ) );',
        '  vec2 uv = vUv.xy / vUv.w + n * 0.0013 * ( 1.0 - far );',
        '  float s = 0.0009;',
        '  vec4 base = texture2D( tDiffuse, uv ) * 0.4;',
        '  base += texture2D( tDiffuse, uv + vec2( s, 0.0 ) ) * 0.15 + texture2D( tDiffuse, uv - vec2( s, 0.0 ) ) * 0.15;',
        '  base += texture2D( tDiffuse, uv + vec2( 0.0, s ) ) * 0.15 + texture2D( tDiffuse, uv - vec2( 0.0, s ) ) * 0.15;',
        // the sky is left out of the mirror's picture (see onBeforeRender below), so where the picture is empty the
        // water shows the sky along the reflected ray, drawn as the sky is
        '  vec3 ray = reflect( normalize( vWorld - cameraPosition ), vec3( 0.0, 1.0, 0.0 ) );',
        '  vec3 sky = mix( uLow, uTop, pow( clamp( ray.y, 0.0, 1.0 ), 0.55 ) );',
        // the mirror's picture is linear and not yet tone-mapped (as the scene is on screen); the sky is drawn without
        // tone mapping, as the sky itself is, so only the picture is mapped: otherwise the water's far edge shows
        '  float a = clamp( base.a, 0.0, 1.0 );',
        '  vec3 refl = base.rgb;',
        '  #ifdef TONE_MAPPING',
        '  refl = toneMapping( refl );',
        '  #endif',
        '  vec3 seen = refl + sky * ( 1.0 - a );',
        // water reflects less looking down into it than across it
        '  vec3 view = normalize( vWorld - cameraPosition );',
        '  float fres = mix( 0.82, 1.0, exp( -abs( view.y ) * 25.0 ) );',
        '  vec3 col = mix( seen * fres, uTint, 0.08 );',
        // and the far water melts into the sky's horizon, so it has no edge: by how low the eye looks, not how far
        '  col = mix( col, uLow, 1.0 - smoothstep( 0.002, 0.04, -view.y ) );',
        '  gl_FragColor = vec4( col, 1.0 );',
        '  #include <colorspace_fragment>',
        '}',
      ].join('\n'),
    };
    const water = new Reflector(new THREE.CircleGeometry(SKY_R, 96), { textureWidth: Math.round(size.x), textureHeight: Math.round(size.y), clipBias: 0.003, shader });
    water.rotation.x = -Math.PI / 2;
    water.position.y = Math.max(...(described.stations ?? []).map((s) => s.position[2]!), 0) + 0.12;
    water.name = 'place-water';
    // the mirror draws the scene without the sky: the sky is drawn into the water by its shader, untouched by the tone
    // mapping the mirrored timber and leaves need (drawn through it, the sky would come out greyed)
    const mirror = water.onBeforeRender;
    water.onBeforeRender = function (...args: Parameters<typeof mirror>) {
      sky.visible = false;
      mirror.apply(this, args);
      sky.visible = true;
    };
    group.add(water);
  }

  // ---- a sea of cloud below the hill, and far peaks standing out of it ----------------------------------------------
  if (setting === 'clouds') {
    const cr = seeded(4242);
    const puffs: THREE.Matrix4[] = [];
    const cloudN = noise2(55);
    for (let i = 0; i < 2600; i++) {
      const r = Math.sqrt(40 * 40 + cr() * (225 * 225 - 40 * 40));
      const a = cr() * Math.PI * 2;
      const x = r * Math.cos(a);
      const z = r * Math.sin(a);
      const lift = cloudN(x, z, 40);
      if (cr() > 0.3 + 0.7 * lift) continue;
      const rad = 5 + 13 * cr() * (0.5 + lift);
      puffs.push(new THREE.Matrix4().compose(new THREE.Vector3(x, -34 + 9 * lift + rad * 0.15, z), q.setFromEuler(e.set(0, cr() * 6, 0)), new THREE.Vector3(rad, rad * 0.55, rad)));
    }
    const cloudMat = new THREE.MeshLambertMaterial({ color: 0xf6f4ee, emissive: 0x8d8f92 });
    const clouds = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 3), cloudMat, puffs.length);
    puffs.forEach((m, i) => clouds.setMatrixAt(i, m));
    clouds.frustumCulled = false;
    clouds.name = 'place-clouds';
    group.add(clouds);
    const floor = new THREE.Mesh(new THREE.CircleGeometry(SKY_R, 64), new THREE.MeshBasicMaterial({ color: 0xeeece6 }));
    floor.rotation.x = -Math.PI / 2;
    floor.position.y = -33;
    group.add(floor);
    // far peaks, snow above a line, standing out of the cloud
    const peakGeo = new THREE.ConeGeometry(1, 1, 24, 8);
    const pp = peakGeo.getAttribute('position') as THREE.BufferAttribute;
    const pc: number[] = [];
    const rock = new THREE.Color(0x8d96a0);
    const snow = new THREE.Color(0xf3f4f2);
    for (let i = 0; i < pp.count; i++) {
      const y = pp.getY(i) + 0.5;
      pp.setX(i, pp.getX(i) * (1 + 0.06 * Math.sin(i * 2.7)));
      pp.setZ(i, pp.getZ(i) * (1 + 0.06 * Math.cos(i * 1.9)));
      const k = THREE.MathUtils.smoothstep(y, 0.55, 0.7);
      pc.push(rock.r + (snow.r - rock.r) * k, rock.g + (snow.g - rock.g) * k, rock.b + (snow.b - rock.b) * k);
    }
    peakGeo.setAttribute('color', new THREE.Float32BufferAttribute(pc, 3));
    peakGeo.computeVertexNormals();
    const peakMat = new THREE.MeshLambertMaterial({ vertexColors: true });
    for (let i = 0; i < 18; i++) {
      const a = (i / 14) * Math.PI * 2 + cr() * 0.3;
      const r = 185 + cr() * 35;
      const h = 34 + cr() * 38;
      const peak = new THREE.Mesh(peakGeo, peakMat);
      peak.scale.set(h * (1.0 + 0.5 * cr()), h, h * (1.0 + 0.5 * cr()));
      peak.position.set(r * Math.cos(a), -40 + h / 2, r * Math.sin(a));
      peak.rotation.y = cr() * 6;
      group.add(peak);
    }
  }

  // ---- shade far enough out that no camera sees where it stops ------------------------------------------------------
  const sun = paper.sun;
  const cam = sun.shadow.camera;
  cam.left = cam.bottom = -46;
  cam.right = cam.top = 46;
  cam.near = -120;
  cam.far = 220;
  cam.updateProjectionMatrix();
  const max = Math.min(8192, paper.renderer.capabilities.maxTextureSize);
  sun.shadow.mapSize.set(max, max);
  sun.shadow.map?.dispose();
  (sun.shadow as unknown as { map: THREE.WebGLRenderTarget | null }).map = null;
  sun.shadow.radius = 3;
  paper.shadeChanged();
  // the paper's own ground shows only shade on a clear sheet: here the drawn ground does that
  paper.scene.traverse((o) => {
    const m = (o as THREE.Mesh).material as THREE.Material | undefined;
    if (m && (m as THREE.ShadowMaterial).isShadowMaterial) o.visible = false;
  });
  return { group, heightAt, mown };
}
