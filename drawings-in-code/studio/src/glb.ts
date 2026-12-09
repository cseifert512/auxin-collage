// Any building as a .glb, drawn under the studio's own light from a fixed camera, so that its passes (passes.ts) can
// be taken for styling elsewhere. Its own materials are kept; every edge where faces meet at more than 28 degrees is
// drawn as a line, as the timber's are in the studio.
//   glb.html?plate&glb=<path from the repository's top, or /@fs/ address>&eye=x,y,z&at=x,y,z&fov=34[&stroke=2][&lines=0]
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { LineMaterial } from 'three/addons/lines/LineMaterial.js';
import { LineSegments2 } from 'three/addons/lines/LineSegments2.js';
import { LineSegmentsGeometry } from 'three/addons/lines/LineSegmentsGeometry.js';
import { makePaper } from './paper.ts';
import { type Category, makePasses } from './passes.ts';

const url = new URL(location.href).searchParams;
const three = (name: string) => {
  const v = (url.get(name) ?? '').split(',').map(Number);
  if (v.length !== 3 || !v.every(Number.isFinite)) throw new Error(`?${name}= is three numbers: x,y,z in three.js axes`);
  return v;
};
const file = url.get('glb');
if (!file) throw new Error('?glb= names the .glb to draw');
const STROKE = Number(url.get('stroke') ?? 1) || 1;

const still = { eye: [0, 1.6, 10], target: [0, 1.6, 0], lensMm: 35 };
const paper = makePaper(document.getElementById('sheet') as HTMLCanvasElement, { approach: still, inside: still, approachTall: { eye: still.eye, target: still.target, acrossDeg: 40 }, middle: [0, 0] });
paper.setSun(new THREE.Vector3(-0.609, 0.669, 0.426));
paper.resize();

const gltf = await new GLTFLoader().loadAsync(file.startsWith('/') || file.includes('://') ? file : `/@fs/${file}`);
gltf.scene.updateMatrixWorld(true);
// ?hide=<node>,<node>: leave those nodes out (a building's plants, to draw it bare)
for (const name of (url.get('hide') ?? '').split(',').filter(Boolean)) {
  const node = gltf.scene.getObjectByName(name);
  if (!node) throw new Error(`?hide=${name}: the .glb has no node of that name`);
  node.visible = false;
}
const edges: number[] = [];
const v = new THREE.Vector3();
gltf.scene.traverse((o) => {
  const mesh = o as THREE.Mesh;
  if (!mesh.isMesh) return;
  let shown = true;
  mesh.traverseAncestors((a) => (shown &&= a.visible));
  if (!shown || !mesh.visible) return;
  mesh.castShadow = mesh.receiveShadow = true;
  // plants are not drawn in line: their leaves would be a scribble of creases
  let leafy = false;
  mesh.traverseAncestors((a) => (leafy ||= /leaf|leaves|foliage|plant/i.test(a.name)));
  if (leafy || /leaf|leaves|foliage|plant/i.test(`${mesh.name} ${(mesh.material as THREE.Material).name}`)) return;
  const creases = new THREE.EdgesGeometry(mesh.geometry, 28);
  const p = creases.getAttribute('position');
  for (let i = 0; i < p.count; i++) {
    v.fromBufferAttribute(p, i).applyMatrix4(mesh.matrixWorld);
    edges.push(v.x, v.y, v.z);
  }
  creases.dispose();
});
const ink = new LineMaterial({ color: 0x33261b, linewidth: 0.85 * STROKE, toneMapped: false });
const lines = new LineSegments2(new LineSegmentsGeometry().setPositions(edges.length ? edges : [0, 0, 0, 0, 0, 0]), ink);
lines.frustumCulled = false;
lines.visible = url.get('lines') !== '0' && edges.length > 0;
paper.scene.add(gltf.scene, lines);
paper.frame(new THREE.Box3().setFromObject(gltf.scene));
paper.setView('approach');
paper.fix(three('eye'), three('at'), Number(url.get('fov') ?? 34));
// ?shift=x,y: a lens shift as Blender gives it (fractions of the picture's larger side), so a level camera keeps
// verticals upright and still frames a tall building, matching a Blender render pixel for pixel
const shift = (url.get('shift') ?? '').split(',').map(Number);
if (shift.length === 2 && shift.every(Number.isFinite)) {
  const camera = paper.camera() as THREE.PerspectiveCamera;
  const size = paper.renderer.getSize(new THREE.Vector2());
  const big = Math.max(size.x, size.y);
  camera.setViewOffset(size.x, size.y, shift[0]! * big, -shift[1]! * big, size.x, size.y);
  camera.updateProjectionMatrix();
}

const named: [RegExp, Category][] = [
  [/leaf|leaves|foliage|ivy|plant|green|moss|hedge/i, 'leaf'],
  [/flower|bloom|petal/i, 'flower'],
  [/cable|wire|rope|line/i, 'cable'],
  [/stem|trunk|branch|vine/i, 'stem'],
  [/timber|wood|glulam|clt|oak|larch|pine|board|beam|rib/i, 'timber'],
];
const passes = makePasses(paper.renderer, paper.scene, (o, m) => {
  if (o === lines) return 'line';
  const name = `${m.name} ${o.name}`;
  return named.find(([re]) => re.test(name))?.[1] ?? 'other';
});

function render(): void {
  paper.shadeChanged();
  paper.render();
}
render();

Object.assign(window, {
  studio: {
    paper,
    render,
    passes: { take: (name: 'id' | 'depth' | 'normal' | 'shade' | 'lines', lineScale?: number) => passes.take(name, paper.camera(), lineScale), legend: passes.legend },
  },
});
