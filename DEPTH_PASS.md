# DEPTH_PASS: a real depth image of Scene A for eye.py

Status: tested on a small stand-in scene, **not yet run on Scene A**, whose source is not in this folder.

## 1. Add the module

Save this next to the scene's main script as `depth_pass.js` (same file as `depth_test/depth_pass.js`).

```js
import * as THREE from 'three';

/**
 * Render a REAL, linear depth pass of the live scene and return it as an 8-bit PNG blob.
 * near = white (255), far = dark (1), background with no geometry = 0.
 * Keeps the original materials, so vertex displacement, skinning and instancing stay correct.
 *
 * opts.width/height : MUST match the beauty render (Scene A: 2388 x 1668)
 * opts.range        : [near, far] in world units. Omit on the first run, then reuse the
 *                     returned range so before/after passes are comparable.
 * opts.skip(obj)    : extra objects to leave out (light-shaft planes, fog cards, sparkles)
 */
export async function renderDepthPNG(renderer, scene, camera, opts = {}) {
  const { width = 2388, height = 1668, range = null, skip = () => false } = opts;
  if (!camera.isPerspectiveCamera) throw new Error('perspective camera expected');
  const caps = renderer.capabilities;
  if (caps.reversedDepthBuffer || caps.reverseDepthBuffer) throw new Error('reversed depth buffer: not supported here');

  // 1) hide non-surfaces, force every remaining material (ice included) to write depth
  const hidden = [], mats = new Map();
  scene.traverse(o => {
    if (!o.visible) return;
    const list = o.material ? [].concat(o.material) : [];
    const additive = list.some(m => m.blending === THREE.AdditiveBlending);
    if (o.isPoints || o.isSprite || o.isLine || additive || skip(o)) { hidden.push(o); return; }
    list.forEach(m => mats.set(m, m.depthWrite));
  });
  hidden.forEach(o => { o.visible = false; });
  mats.forEach((_, m) => { m.depthWrite = true; });

  // 2) scene -> depth texture, 3) depth texture -> linear view distance (float)
  const rtScene = new THREE.WebGLRenderTarget(width, height, {
    depthTexture: new THREE.DepthTexture(width, height, THREE.FloatType),
  });
  const rtLinear = new THREE.WebGLRenderTarget(width, height, {
    type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false,
  });
  const quadMat = new THREE.ShaderMaterial({
    uniforms: {
      tDepth: { value: rtScene.depthTexture },
      near: { value: camera.near }, far: { value: camera.far },
      logDepth: { value: !!caps.logarithmicDepthBuffer },
    },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: `
      varying vec2 vUv; uniform sampler2D tDepth; uniform float near, far; uniform bool logDepth;
      void main(){
        float d = texture2D(tDepth, vUv).x;
        float dist = logDepth ? exp2(d * log2(far + 1.0)) - 1.0
                              : (near * far) / (far - d * (far - near));
        gl_FragColor = vec4(d >= 1.0 ? -1.0 : dist, 0.0, 0.0, 1.0);
      }`,
    depthTest: false, depthWrite: false,
  });
  const quadScene = new THREE.Scene();
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMat);
  quad.frustumCulled = false; quadScene.add(quad);

  const prevTarget = renderer.getRenderTarget();
  const buf = new Float32Array(width * height * 4);
  try {
    renderer.setRenderTarget(rtScene); renderer.clear(); renderer.render(scene, camera);
    renderer.setRenderTarget(rtLinear); renderer.render(quadScene, new THREE.Camera());
    renderer.readRenderTargetPixels(rtLinear, 0, 0, width, height, buf);
  } finally {
    renderer.setRenderTarget(prevTarget);
    hidden.forEach(o => { o.visible = true; });
    mats.forEach((dw, m) => { m.depthWrite = dw; });
    rtScene.depthTexture.dispose(); rtScene.dispose(); rtLinear.dispose(); quadMat.dispose(); quad.geometry.dispose();
  }

  // 4) fit to 8 bit. 0.5-99.5 percentile keeps one stray far object from crushing the hall
  let [n, f] = range ?? [0, 0];
  if (!range) {
    const v = []; for (let i = 0; i < buf.length; i += 4 * 7) if (buf[i] > 0) v.push(buf[i]);
    if (!v.length) throw new Error('depth pass is empty');
    v.sort((a, b) => a - b);
    n = v[Math.floor(v.length * 0.005)]; f = v[Math.floor(v.length * 0.995)];
  }
  const cv = document.createElement('canvas'); cv.width = width; cv.height = height;
  const ctx = cv.getContext('2d'); const img = ctx.createImageData(width, height);
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const d = buf[((height - 1 - y) * width + x) * 4];           // WebGL rows start at the bottom
    const t = Math.min(1, Math.max(0, (d - n) / (f - n)));
    const g = d < 0 ? 0 : Math.round(255 - 254 * t);
    const o = (y * width + x) * 4; img.data[o] = img.data[o + 1] = img.data[o + 2] = g; img.data[o + 3] = 255;
  }
  ctx.putImageData(img, 0, 0);
  const blob = await new Promise(r => cv.toBlob(r, 'image/png'));
  return { blob, range: [n, f] };
}

export async function saveDepthPNG(renderer, scene, camera, opts = {}) {
  const { blob, range } = await renderDepthPNG(renderer, scene, camera, opts);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = opts.filename ?? 'sceneA_depth.png'; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  console.log('depth range (reuse as opts.range):', JSON.stringify(range));
  return range;
}
```

## 2. Call it from the scene

Use the same camera and pose as the frozen render. Pass the plain `WebGLRenderer`, not the `EffectComposer`.

```js
import { saveDepthPNG } from './depth_pass.js';

// after everything has loaded and the final camera pose is set
const range = await saveDepthPNG(renderer, scene, camera, {
  width: 2388, height: 1668,                 // same size as sceneA.jpg
  filename: 'sceneA_depth.png',
  skip: o => o.userData.noDepth === true,    // tag haze cards and light-shaft planes with this
  // range: [near, far],                     // after the first run, paste the logged range here
});
```

The browser downloads `sceneA_depth.png`. Near is white, far is dark, empty background is 0.

## 3. Run eye.py

Put `sceneA_depth.png` in this folder, then:

```bash
./venv/bin/python3 eye.py sceneA.jpg --depth sceneA_depth.png --out eye_sceneA_realdepth
./venv/bin/python3 -c "import json; assert json.load(open('eye_sceneA_realdepth/report.json'))['real_depth'] is True"
```

Keep the second line: if the depth path is wrong, `eye.py` falls back to pseudo-depth without an error, and only `real_depth` shows it. The real depth map is still saved under the name `pseudo_depth.png`.

If the camera pose no longer matches `sceneA.jpg` exactly, save a new beauty render from the same pose and use that as the first argument.

## Why not `scene.overrideMaterial = new MeshDepthMaterial()`

- Its grey values are not linear in distance, so with a perspective camera most of the hall is squeezed into a narrow band.
- It replaces every material, so any shape made in a custom vertex shader (snow drifts, for example) goes back to the undisplaced mesh.
- It also draws glow planes, sparkles and haze cards as solid surfaces unless they are hidden.

The module keeps the original materials, reads the GPU depth buffer and converts it to linear distance.

## Test result

`depth_test/run_test.py`, three.js r160, headless Chromium. Distances read back from the 8-bit PNG (one grey step = 0.067 units):

| Surface | True distance | Normal depth buffer | Logarithmic depth buffer |
|---|---|---|---|
| Transmissive ice | 5 | 5.004 | 5.004 |
| Transparent ice with `depthWrite: false` | 8 | 8.016 | 8.016 |
| Opaque box | 10 | 10.024 | 10.024 |
| Plane displaced in a custom vertex shader | 12 | 12.031 | 12.031 |
| Instanced mesh | 14 | 13.972 | 13.972 |
| Back wall | 20 | 19.996 | 19.996 |

An additive glow plane and a sparkle point placed in front were both left out, and the scene's settings were restored afterwards. `eye.py --depth` on the result reported `"real_depth": true`.

## Reading the result

- Use `depth.std` and `depth.strong_edge_ratio`, and compare Scene A before and after a change with the same `range`.
- Do not rely on `depth.flat_ratio`. Its threshold is 5 on an 8-bit image, so smooth real depth counts as flat almost everywhere (0.9888 in the test scene).
- Do not compare real depth with `eye_ref`: the reference is a photo and only has pseudo-depth.
- Reversed depth buffers and orthographic cameras are not supported; the module stops with an error.
