// Passes: the same picture taken apart, for styling it elsewhere (collage/styles.py).
//
// Every material in the scene is given a few lines at the very end of its fragment shader. With the pass set to 0
// (always, unless asked) they do nothing, and the picture is drawn as it always is. Set to another pass, each pixel
// is written as one plain fact about what is there instead of its colour:
//
//   id      which kind of thing is in front: R the category's number, G the material's number (see `legend`),
//           exact bytes, no antialiasing, alpha 0 where nothing is
//   depth   how far away it is along the camera's axis, in metres, as a 24-bit number over R, G, B:
//           metres = (R * 65536 + G * 256 + B) / 16777215 * DEPTH_RANGE_M; no antialiasing
//   normal  which way the surface faces, in the camera's axes, as RGB = normal * 0.5 + 0.5; no antialiasing
//   shade   how much light falls on it, its own colour taken out: grey = sqrt(clamp(L / 8)), where L is the
//           luminance of the diffuse light reaching it (sun, sky and shadow included); antialiased
//   lines   the drawn lines alone: R the timber's edges, G the training lines; everything else black but solid,
//           so lines behind a leaf are hidden; antialiased, and drawn `lineScale` times their usual width
//
// Only the studio's own drawing is touched: no camera, light or object is moved, and the passes are taken from the
// same camera at the same size as the picture.
import * as THREE from 'three';

export const DEPTH_RANGE_M = 256;
export type PassName = 'id' | 'depth' | 'normal' | 'shade' | 'lines';
const MODES: Record<PassName, number> = { id: 1, depth: 2, normal: 3, shade: 4, lines: 5 };
/** Passes read exactly, pixel by pixel: drawn without antialiasing, into a target of their own. */
const EXACT: PassName[] = ['id', 'depth', 'normal'];

export const CATEGORIES = ['none', 'timber', 'line', 'cable', 'stem', 'leaf', 'flower', 'fruit', 'appendage', 'band', 'litter', 'other'] as const;
export type Category = (typeof CATEGORIES)[number];

const pass = { value: 0 };
/** near, far, and 1 for a parallel camera */
const cam = { value: new THREE.Vector3(0.1, 100, 0) };

function patchFragment(source: string, lit: boolean): string {
  const head = 'uniform float uPass;\nuniform vec3 uPassId;\nuniform vec3 uPassCam;\n';
  const tail = /* glsl */ `
  if ( uPass > 0.5 ) {
    if ( uPass < 1.5 ) {
      gl_FragColor = vec4( uPassId, 1.0 );
    } else if ( uPass < 2.5 ) {
      float d = gl_FragCoord.z;
      float n = uPassCam.x, f = uPassCam.y;
      float viewZ = uPassCam.z > 0.5 ? d * ( n - f ) - n : ( n * f ) / ( ( f - n ) * d - f );
      float q = floor( clamp( -viewZ / ${DEPTH_RANGE_M.toFixed(1)}, 0.0, 1.0 ) * 16777215.0 );
      float r = floor( q / 65536.0 );
      float g = floor( ( q - r * 65536.0 ) / 256.0 );
      float b = q - r * 65536.0 - g * 256.0;
      gl_FragColor = vec4( r / 255.0, g / 255.0, b / 255.0, 1.0 );
    } else if ( uPass < 3.5 ) {
      ${lit ? 'gl_FragColor = vec4( normalize( normal ) * 0.5 + 0.5, 1.0 );' : 'gl_FragColor = vec4( 0.5, 0.5, 1.0, 1.0 );'}
    } else if ( uPass < 4.5 ) {
      ${
        lit
          ? `vec3 hortiIrr = ( reflectedLight.directDiffuse + reflectedLight.indirectDiffuse ) / max( diffuseColor.rgb, vec3( 0.03 ) );
      float hortiL = dot( hortiIrr, vec3( 0.2126, 0.7152, 0.0722 ) );
      gl_FragColor = vec4( vec3( sqrt( clamp( hortiL / 8.0, 0.0, 1.0 ) ) ), 1.0 );`
          : 'gl_FragColor = vec4( vec3( 0.8 ), 1.0 );'
      }
    } else {
      gl_FragColor = vec4( uPassId.y > 0.5 ? vec3( 0.0, 1.0, 0.0 ) : uPassId.x > 0.5 ? vec3( 1.0, 0.0, 0.0 ) : vec3( 0.0 ), 1.0 );
    }
  }
`;
  return head + source.replace(/\}\s*$/, `${tail}\n}\n`);
}

/**
 * Make a scene able to give its passes. `categorise` names what an object drawn with a material is; materials met
 * later (plants that come into leaf, a timber look swapped) are taken in the next time a pass is drawn.
 */
export function makePasses(renderer: THREE.WebGLRenderer, scene: THREE.Scene, categorise: (object: THREE.Object3D, material: THREE.Material) => Category) {
  const materials: THREE.Material[] = [];
  const known = new Map<THREE.Material, { category: Category; index: number; ids: { value: THREE.Vector3 }; lineKind: { value: THREE.Vector3 } }>();
  const names: string[] = [];

  function take(object: THREE.Object3D, material: THREE.Material): void {
    if (known.has(material)) return;
    const category = categorise(object, material);
    const index = materials.length;
    materials.push(material);
    names.push(`${category}:${material.name || material.type}${(material as { customProgramCacheKey?: () => string }).customProgramCacheKey?.().startsWith('horti3-') ? `:${material.customProgramCacheKey()}` : ''}`);
    const id = new THREE.Vector3(CATEGORIES.indexOf(category) / 255, Math.min(255, index) / 255, 0);
    const entry = { category, index, ids: { value: id }, lineKind: { value: new THREE.Vector3(category === 'line' ? 1 : 0, category === 'cable' ? 1 : 0, 0) } };
    known.set(material, entry);
    const before = material.onBeforeCompile.bind(material);
    const key = material.customProgramCacheKey.bind(material);
    material.onBeforeCompile = (shader, r) => {
      before(shader, r);
      shader.uniforms['uPass'] = pass;
      // the lines pass reads which kind of line from the same uniform as the id pass reads its number
      shader.uniforms['uPassId'] = { get value() { return pass.value === 5 ? entry.lineKind.value : entry.ids.value; } } as unknown as THREE.IUniform;
      shader.uniforms['uPassCam'] = cam;
      const lit = shader.fragmentShader.includes('#include <normal_fragment_begin>') && shader.fragmentShader.includes('reflectedLight');
      shader.fragmentShader = patchFragment(shader.fragmentShader, lit);
    };
    material.customProgramCacheKey = () => `${key()}|passes`;
    material.needsUpdate = true;
  }

  function takeAll(): void {
    scene.traverse((o) => {
      const m = (o as THREE.Mesh).material;
      if (!m) return;
      for (const x of Array.isArray(m) ? m : [m]) take(o, x);
    });
  }

  let exact: THREE.WebGLRenderTarget | null = null;
  const canvas2d = document.createElement('canvas');

  function toPng(pixels: Uint8Array, width: number, height: number, flip: boolean): string {
    canvas2d.width = width;
    canvas2d.height = height;
    const g = canvas2d.getContext('2d')!;
    const image = g.createImageData(width, height);
    const row = width * 4;
    for (let y = 0; y < height; y++) image.data.set(pixels.subarray((flip ? height - 1 - y : y) * row, (flip ? height - y : y + 1) * row), y * row);
    g.putImageData(image, 0, 0);
    return canvas2d.toDataURL('image/png');
  }

  /** One pass of the picture as it now stands, from `camera`, as a PNG data URL the size of the canvas. */
  function take1(name: PassName, camera: THREE.Camera, lineScale = 2): string {
    takeAll();
    const c = camera as THREE.PerspectiveCamera & { isOrthographicCamera?: boolean };
    cam.value.set(c.near, c.far, c.isOrthographicCamera ? 1 : 0);
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    const clearColour = renderer.getClearColor(new THREE.Color());
    const clearAlpha = renderer.getClearAlpha();
    const toneMapping = renderer.toneMapping;
    const widths = new Map<THREE.Material, number>();
    if (name === 'lines') for (const m of materials) if ('linewidth' in m && (m as { isLineMaterial?: boolean }).isLineMaterial) widths.set(m, (m as unknown as { linewidth: number }).linewidth);
    for (const [m, w] of widths) (m as unknown as { linewidth: number }).linewidth = w * lineScale;
    renderer.setClearColor(0x000000, 0);
    pass.value = MODES[name];
    try {
      if (EXACT.includes(name)) {
        if (!exact || exact.width !== size.x || exact.height !== size.y) {
          exact?.dispose();
          exact = new THREE.WebGLRenderTarget(size.x, size.y, { samples: 0, type: THREE.UnsignedByteType, format: THREE.RGBAFormat, colorSpace: THREE.NoColorSpace, depthBuffer: true });
        }
        // LineMaterial sizes its lines by the resolution it is told; a target the size of the canvas keeps them
        renderer.setRenderTarget(exact);
        renderer.clear();
        renderer.render(scene, camera);
        const px = new Uint8Array(size.x * size.y * 4);
        renderer.readRenderTargetPixels(exact, 0, 0, size.x, size.y, px);
        renderer.setRenderTarget(null);
        return toPng(px, size.x, size.y, true);
      }
      renderer.setRenderTarget(null);
      renderer.clear();
      renderer.render(scene, camera);
      return renderer.domElement.toDataURL('image/png');
    } finally {
      pass.value = 0;
      renderer.setRenderTarget(null);
      renderer.setClearColor(clearColour, clearAlpha);
      renderer.toneMapping = toneMapping;
      for (const [m, w] of widths) (m as unknown as { linewidth: number }).linewidth = w;
    }
  }

  return {
    take: take1,
    /** What each category and material number in the id pass means, and how depth and shade are written. */
    legend: () => {
      takeAll();
      return { categories: [...CATEGORIES], materials: names, depthRangeM: DEPTH_RANGE_M, depth: 'metres = (R*65536 + G*256 + B) / 16777215 * depthRangeM, along the camera axis', shade: 'grey = sqrt(clamp(L / 8, 0, 1)), L the diffuse light reaching the surface', normal: 'RGB = view-space normal * 0.5 + 0.5', lines: 'R timber edges, G training lines, antialiased' };
    },
  };
}
