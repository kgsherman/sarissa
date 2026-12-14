// Sarissa-class ACS viewer: scene, lighting, camera, post-processing and the controls.
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { createMaterialLibrary } from './materials.js';
import { createSky } from './sky.js';
import { loadShip } from './ship.js';
import { describePart } from './parts.js';
import { buildSegment, buildSpecs, buildControls, buildViews } from './panels.js';

const BASE = import.meta.env.BASE_URL;
const $ = (id) => document.getElementById(id);

// The models use glTF axes: +X toward the nose, +Y dorsal, radiators in the XZ plane.
const SUN = new THREE.Vector3(0.45, 0.70, 0.55).normalize();   // toward the sun; same lighting as the stills
const SUN_IRRADIANCE = 5.5;
const GLOW = 1.25;

// Everything about the ships on show comes from models/ships.json, which tools/viewer_manifest.py
// writes from the ship definitions: names, variants, specifications, camera views, part
// descriptions and the things that can be posed. Nothing below is specific to one ship.
let manifest = null;
let shipDef = null;        // the ship on show: an entry of manifest.ships
let variantDef = null;     // its variant on show

// ---- renderer -------------------------------------------------------------------------------------------
const canvas = $('view');
let renderer;
try {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
} catch (err) {
  $('load-msg').textContent = 'This browser could not start WebGL 2, which the viewer needs.';
  throw err;
}
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.AgXToneMapping;
renderer.toneMappingExposure = 0.86;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(30, 1, 0.5, 3000);
camera.position.set(196, 48, 96);

const sun = new THREE.DirectionalLight(0xffffff, SUN_IRRADIANCE);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
sun.shadow.bias = -0.0004;
sun.shadow.normalBias = 0.03;
scene.add(sun, sun.target);

const sky = createSky(renderer, SUN, SUN_IRRADIANCE);
scene.add(sky.backdrop);
scene.environment = sky.bake(true);

// ---- engine exhaust (drawn here; the Cycles version is a volume, which glTF cannot carry) ----------------------
const plume = new THREE.Group();
{
  const prof = [[7.6, 0.0], ...[7.6, 5.0, 2.0, -2.0, -10.0, -25.0, -42.0].map((x) => [x, 0.7 + (7.6 - x) * 0.27])];
  const pts = prof.reverse().map(([x, r]) => new THREE.Vector2(r, x));
  const geo = new THREE.LatheGeometry(pts, 48);
  geo.rotateZ(-Math.PI / 2);
  const mat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      varying vec3 vN; varying vec3 vV; varying float vX; varying float vR;
      void main() {
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vR = max(length(position.yz), 1e-3);
        vN = normalMatrix * normalize(vec3(0.27, position.y / vR, position.z / vR));   // cone normal, analytic
        vV = -mv.xyz;
        vX = position.x;
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */ `
      varying vec3 vN; varying vec3 vV; varying float vX; varying float vR;
      void main() {
        // Glow of an expanding jet that is densest on its axis. For a ray crossing the cone, 1 - f*f is the
        // squared miss distance from the axis as a fraction of the radius, so a Gaussian in it gives a soft
        // edge; the column thins as the jet widens. Front and back faces each add half.
        float f = abs(dot(normalize(vN), normalize(vV)));
        float core = exp(-4.0 * (1.0 - f * f));
        float thin = pow(0.7 / max(vR, 0.05), 1.1);      // capped: on the axis this would run to thousands
        float fade = smoothstep(-42.0, -15.0, vX);
        float a = core * thin * fade;
        vec3 col = mix(vec3(0.30, 0.16, 0.95), vec3(1.0, 0.62, 0.95), clamp(a * 1.5, 0.0, 1.0)) * a * 1.5;
        gl_FragColor = vec4(col, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const cone = new THREE.Mesh(geo, mat);
  cone.renderOrder = 10;
  const coreGeo = new THREE.CircleGeometry(0.7, 40);
  coreGeo.rotateY(-Math.PI / 2);
  const core = new THREE.Mesh(coreGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB(5.0, 2.6, 4.2) }));
  core.position.x = 9.45;
  plume.add(cone, core);
  scene.add(plume);
}

// ---- controls ----------------------------------------------------------------------------------------------
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.09;
controls.zoomToCursor = true;
controls.minDistance = 1.5;
controls.maxDistance = 900;
controls.autoRotateSpeed = 0.35;
controls.target.set(63, -1, 0);

// ---- post-processing: contact shading, a little bloom, AgX tone mapping -------------------------------------------
const target = new THREE.WebGLRenderTarget(2, 2, { type: THREE.HalfFloatType, samples: 4 });
const composer = new EffectComposer(renderer, target);
composer.addPass(new RenderPass(scene, camera));
const gtao = new GTAOPass(scene, camera, 2, 2);
gtao.updateGtaoMaterial({ radius: 0.6, distanceExponent: 1.0, thickness: 1.0, scale: 1.45, samples: 16, distanceFallOff: 1.0, screenSpaceRadius: false });
gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 4, radiusExponent: 1, rings: 2, samples: 16 });
{
  // The pass draws its own normal/depth buffer; the backdrop and the exhaust must stay out of it.
  const inner = gtao.render.bind(gtao);
  gtao.render = (...args) => {
    const sv = sky.backdrop.visible, pv = plume.visible;
    sky.backdrop.visible = false;
    plume.visible = false;
    inner(...args);
    sky.backdrop.visible = sv;
    plume.visible = pv;
  };
}
composer.addPass(gtao);
const bloom = new UnrealBloomPass(new THREE.Vector2(2, 2), 0.14, 0.4, 2.2);
composer.addPass(bloom);
composer.addPass(new OutputPass());

// ---- state ---------------------------------------------------------------------------------------------------
const materials = createMaterialLibrary({});
let matParams = null;
const ships = {};
let current = null;
const state = { deploy: 1, deployGoal: 1, controls: {} };      // controls: node name -> degrees
let dirty = true;
let tween = null;
const invalidate = () => { dirty = true; };
controls.addEventListener('change', invalidate);

let hideTimer = 0;
function setLoading(msg, frac, overlay = false) {
  const el = $('loading');
  clearTimeout(hideTimer);
  el.style.visibility = '';
  el.classList.remove('done');
  el.classList.toggle('overlay', overlay);
  $('load-msg').textContent = msg;
  $('load-fill').style.width = `${Math.round(frac * 100)}%`;
}
function doneLoading() {
  $('loading').classList.add('done');                           // fades out; then removed outright, in case the
  hideTimer = setTimeout(() => { $('loading').style.visibility = 'hidden'; }, 700);   // fade never gets to run
}

function applyDeploy() {
  if (!current) return;
  current.setDeploy(state.deploy);
  materialLib().shared.uGlow.value = THREE.MathUtils.clamp((state.deploy - 0.7) / 0.3, 0, 1) * GLOW;
  $('deploy').value = state.deploy;
  $('deploy-val').textContent = `${Math.round(state.deploy * 100)}%`;
  $('deploy-state').textContent = state.deploy > 0.985 ? 'Cruise: deployed and hot'
    : state.deploy < 0.015 ? 'Combat: stowed behind armour' : 'Folding';
  $('btn-deploy').textContent = state.deployGoal > 0.5 ? 'Stow' : 'Deploy';
  invalidate();
}
function applyControls() {
  for (const c of variantDef?.controls ?? []) {
    const deg = state.controls[c.node] ?? c.rest;
    current?.setControl(c.node, c.axis, THREE.MathUtils.degToRad(deg - c.rest));
    const out = $('ctl-val-' + c.node);
    if (out) out.textContent = `${Math.round(deg)}°`;
  }
  invalidate();
}

let lib = null;
function materialLib() { return lib ?? materials; }

// ---- views ---------------------------------------------------------------------------------------------------
// Whole-ship views give a direction to look from ("fit"); the rest are fixed cameras placed for this variant.
function viewPose(view) {
  const box = current.box;
  if (view.fit) {
    // Fit the ship's bounding box in the frame from this direction, then slide the aim point until the
    // box is centred on screen, and repeat (the two depend on each other under perspective).
    const tgt = new THREE.Vector3((box.min.x + box.max.x) / 2, -1, 0);
    const v = new THREE.Vector3(...view.fit).normalize();
    const right = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), v).normalize();
    const up = new THREE.Vector3().crossVectors(v, right);
    const m = 1 - (view.margin ?? 0.1);
    const tanV = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)), tanH = tanV * camera.aspect;
    const c = new THREE.Vector3();
    let d = 0;
    for (let pass = 0; pass < 6; pass++) {
      d = 0;
      for (let i = 0; i < 8; i++) {
        c.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(tgt);
        const along = c.dot(v);
        d = Math.max(d, along + Math.abs(c.dot(right)) / (tanH * m), along + Math.abs(c.dot(up)) / (tanV * m));
      }
      let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
      for (let i = 0; i < 8; i++) {
        c.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).sub(tgt);
        const z = d - c.dot(v);
        x0 = Math.min(x0, c.dot(right) / z); x1 = Math.max(x1, c.dot(right) / z);
        y0 = Math.min(y0, c.dot(up) / z); y1 = Math.max(y1, c.dot(up) / z);
      }
      tgt.addScaledVector(right, (x0 + x1) / 2 * d).addScaledVector(up, (y0 + y1) / 2 * d);
    }
    return { pos: tgt.clone().addScaledVector(v, d), tgt };
  }
  return { pos: new THREE.Vector3(...view.pos), tgt: new THREE.Vector3(...view.tgt) };
}

function goToView(view, instant = false) {
  const { pos, tgt } = viewPose(view);
  for (const b of $('views').children) b.classList.toggle('on', b.textContent === view.name);
  if (instant) {
    camera.position.copy(pos);
    controls.target.copy(tgt);
    controls.update();
    invalidate();
    return;
  }
  tween = { t: 0, p0: camera.position.clone(), t0: controls.target.clone(), p1: pos, t1: tgt };
}

// A preset stays highlighted until the user actually moves the camera (a click to identify a part does not count).
let userMoving = false;
controls.addEventListener('start', () => { tween = null; userMoving = true; });
controls.addEventListener('end', () => { userMoving = false; });
controls.addEventListener('change', () => {
  if (userMoving) for (const b of $('views').children) b.classList.remove('on');
});
canvas.addEventListener('wheel', () => { for (const b of $('views').children) b.classList.remove('on'); }, { passive: true });

// ---- ships and variants -------------------------------------------------------------------------------------
/** Where a point at x in one variant belongs in another: parts keep their names, so a point 30% of the
 *  way along the tank section stays 30% of the way along it. */
function mapStation(x, from, to) {
  for (const [name, a, b] of from) {
    if (x >= a && x <= b) {
      const other = to.find((t) => t[0] === name);
      if (other) return other[1] + (other[2] - other[1]) * (b > a ? (x - a) / (b - a) : 0);
    }
  }
  const [f0, f1] = [from[0][1], from[from.length - 1][2]], [t0, t1] = [to[0][1], to[to.length - 1][2]];
  return x < f0 ? t0 + (x - f0) : x > f1 ? t1 + (x - f1) : t0 + (t1 - t0) * (x - f0) / (f1 - f0);
}

function showShip(key) {
  shipDef = manifest.ships.find((s) => s.key === key) ?? manifest.ships[0];
  $('ship-name').textContent = shipDef.name;
  $('ship-tagline').textContent = shipDef.tagline;
  $('load-title').textContent = shipDef.name;
  document.title = `${shipDef.name} viewer`;
  buildSegment($('ship'), manifest.ships.map((s) => [s.key, s.name]), shipDef.key, (k) => { if (k !== shipDef.key) showShip(k); });
  $('ship').hidden = manifest.ships.length < 2;
  buildSegment($('variant'), shipDef.variants.map((v) => [v.key, v.label]), null, (k) => showVariant(k));
  $('variant').hidden = shipDef.variants.length < 2;
  current = null;
  return showVariant(shipDef.variants[0].key, true);
}

async function showVariant(key, newShip = false) {
  const def = shipDef.variants.find((v) => v.key === key);
  if (!def || (def === variantDef && !newShip)) return;
  const first = Object.keys(ships).length === 0;
  const fresh = first || newShip;
  if (!ships[def.model]) {
    setLoading(first ? 'Loading model' : 'Loading the other variant', 0, !first);
    try {
      if (!matParams) {
        matParams = (await (await fetch(`${BASE}models/materials.json`)).json()).materials;
        lib = createMaterialLibrary(matParams);
      }
      const poseable = def.controls.map((c) => c.node);
      const ship = await loadShip(`${BASE}models/${def.model}.glb`, lib, (a, b) => setLoading(first ? 'Loading model' : 'Loading the other variant', 0.9 * a / b, !first), poseable);
      setLoading('Preparing', 0.95, !first);
      scene.add(ship.root, ship.display);
      ships[def.model] = ship;
      console.info(`[viewer] ${def.model}:`, ship.stats);
    } catch (err) {
      console.error(err);
      $('load-msg').textContent = `Could not load the model: ${err.message}`;
      return;
    }
  }
  for (const [k, s] of Object.entries(ships)) s.root.visible = s.display.visible = k === def.model;
  const prevDef = variantDef;
  current = ships[def.model];
  variantDef = def;
  for (const b of $('variant').children) b.classList.toggle('on', b.dataset.key === def.key);
  buildSpecs($('specs'), def.specs, shipDef.common_specs);
  $('sec-radiators').hidden = !def.folds;
  state.controls = Object.fromEntries(def.controls.map((c) => [c.node, state.controls[c.node] ?? c.rest]));
  buildControls($('controls'), def.controls, state.controls, (node, deg) => { state.controls[node] = deg; applyControls(); });
  const lit = [...$('views').children].find((b) => b.classList.contains('on'))?.textContent;
  buildViews($('views'), def.views, (view) => current && goToView(view));
  applyDeploy();
  applyControls();
  if (fresh) {
    goToView(def.views[0], true);
  } else if (prevDef) {
    // keep looking at the same part of the ship
    const shift = mapStation(controls.target.x, prevDef.stations, def.stations) - controls.target.x;
    camera.position.x += shift;
    controls.target.x += shift;
    controls.update();
    for (const b of $('views').children) b.classList.toggle('on', b.textContent === lit);
  }
  $('part').hidden = true;
  // wait for one drawn frame, but never hold the overlay if the tab is in the background and frames are paused
  await Promise.race([new Promise((r) => requestAnimationFrame(r)), new Promise((r) => setTimeout(r, 400))]);
  doneLoading();
  invalidate();
}

// ---- inputs ---------------------------------------------------------------------------------------------------------
$('deploy').addEventListener('input', (e) => {
  state.deploy = state.deployGoal = parseFloat(e.target.value);
  state.deployGoal = state.deploy > 0.5 ? 1 : 0;
  deployAnim = false;
  applyDeploy();
});
let deployAnim = false;
$('btn-deploy').addEventListener('click', () => {
  state.deployGoal = state.deployGoal > 0.5 ? 0 : 1;
  deployAnim = true;
  $('btn-deploy').textContent = state.deployGoal > 0.5 ? 'Stow' : 'Deploy';
});
$('opt-plume').addEventListener('change', (e) => { plume.visible = e.target.checked; invalidate(); });
$('opt-earth').addEventListener('change', (e) => { scene.environment = sky.bake(e.target.checked); invalidate(); });
$('opt-ao').addEventListener('change', (e) => { gtao.enabled = e.target.checked; invalidate(); });
$('opt-spin').addEventListener('change', (e) => { controls.autoRotate = e.target.checked; invalidate(); });

function togglePanels() {
  const bare = document.body.classList.toggle('bare');
  $('toggle-ui').textContent = bare ? 'Show panels' : 'Hide panels';
}
$('toggle-ui').addEventListener('click', togglePanels);
window.addEventListener('keydown', (e) => {
  if (e.key.toLowerCase() === 'h' && !e.ctrlKey && !e.metaKey && !e.altKey && e.target.tagName !== 'INPUT') togglePanels();
});

// click (not drag) to identify a part
const raycaster = new THREE.Raycaster();
let down = null;
canvas.addEventListener('pointerdown', (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
canvas.addEventListener('pointerup', (e) => {
  if (!down || !current) return;
  const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
  const quick = performance.now() - down.t < 500;
  down = null;
  if (moved > 4 || !quick || e.button !== 0) return;
  const r = canvas.getBoundingClientRect();
  raycaster.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  const hit = raycaster.intersectObjects(current.pickables, false)[0];
  const el = $('part');
  if (!hit) { el.hidden = true; return; }
  const [title, text] = describePart(current.nameOfHit(hit), shipDef.notes);
  el.replaceChildren();
  const b = document.createElement('b'), s = document.createElement('span');
  b.textContent = title;
  s.textContent = text;
  el.append(b, s);
  el.hidden = false;
});

// ---- per-frame --------------------------------------------------------------------------------------------------------
function resize() {
  const w = window.innerWidth, h = window.innerHeight;
  const pr = Math.min(window.devicePixelRatio, 2);
  renderer.setPixelRatio(pr);
  renderer.setSize(w, h, false);
  composer.setPixelRatio(pr);
  composer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
  invalidate();
}
window.addEventListener('resize', resize);

const sphere = new THREE.Sphere();
const tmp = new THREE.Vector3();
// The shadow map's own sideways and upward directions (the light looks along -SUN with +Y up).
const SHADOW_X = new THREE.Vector3().crossVectors(new THREE.Vector3(0, 1, 0), SUN).normalize();
const SHADOW_Y = new THREE.Vector3().crossVectors(SUN, SHADOW_X);
let shadowHalf = 0, aoDistance = 0;

/** The power of `step` at or above `value`; keeps `current` until the value has moved clearly past it. */
function rungAbove(value, current, step) {
  if (current > 0 && current >= value && value > current / (step * Math.sqrt(step))) return current;
  return Math.pow(step, Math.ceil(Math.log(value) / Math.log(step)));
}
function rungBelow(value, current, step) {
  if (current > 0 && current <= value && value < current * step * Math.sqrt(step)) return current;
  return Math.pow(step, Math.floor(Math.log(value) / Math.log(step)));
}

function fitFrustums() {
  const box = current.box;
  box.getBoundingSphere(sphere);
  const d = camera.position.distanceTo(controls.target);
  // camera clip planes hug the ship, which keeps depth precise enough for 2 mm stand-off lettering
  const dBox = box.distanceToPoint(camera.position);
  camera.near = THREE.MathUtils.clamp(Math.max(dBox * 0.6, d * 0.01), 0.05, 40);
  camera.far = dBox + sphere.radius * 2 + 60;
  camera.updateProjectionMatrix();
  // One shadow map that covers the whole ship from far away and tightens up for close views.
  // Two things keep the shadows from crawling while the camera moves: the map's size changes in
  // steps (with slack before each step), and its centre moves only by whole texels, so the map does
  // not slide under the ship as the aim point drifts.
  const full = sphere.radius + 6;
  shadowHalf = rungAbove(THREE.MathUtils.clamp(d * 0.75, 14, full), shadowHalf, 1.25);
  const half = Math.min(full, shadowHalf);
  const c = tmp.copy(half >= full ? sphere.center : controls.target);
  if (half < full) c.clamp(box.min, box.max);
  const texel = 2 * half / sun.shadow.mapSize.x;
  c.addScaledVector(SHADOW_X, Math.round(c.dot(SHADOW_X) / texel) * texel - c.dot(SHADOW_X));
  c.addScaledVector(SHADOW_Y, Math.round(c.dot(SHADOW_Y) / texel) * texel - c.dot(SHADOW_Y));
  sun.target.position.copy(c);
  sun.position.copy(c).addScaledVector(SUN, 320);
  const sc = sun.shadow.camera;
  sc.left = sc.bottom = -half;
  sc.right = sc.top = half;
  sc.near = 30;
  sc.far = 640;
  sc.updateProjectionMatrix();
  // the contact-shading radius follows the distance in steps too
  const aoWas = aoDistance;
  aoDistance = rungBelow(Math.max(d, 1), aoDistance, 1.4);
  if (aoDistance !== aoWas) gtao.updateGtaoMaterial({ radius: THREE.MathUtils.clamp(aoDistance * 1.2 * 0.012, 0.3, 2.5) });
}

const clock = new THREE.Clock();
renderer.setAnimationLoop(() => {
  const real = clock.getDelta();
  const dt = Math.min(real, 0.1);                               // camera moves ease in steps; the fold keeps real time
  if (tween) {
    tween.t = Math.min(1, tween.t + dt / 1.1);
    const k = tween.t < 0.5 ? 4 * tween.t ** 3 : 1 - (-2 * tween.t + 2) ** 3 / 2;
    camera.position.lerpVectors(tween.p0, tween.p1, k);
    controls.target.lerpVectors(tween.t0, tween.t1, k);
    if (tween.t >= 1) tween = null;
    dirty = true;
  }
  if (deployAnim && current) {
    const step = Math.min(real, 1) / 9;                          // nine seconds, stowed to deployed
    const dir = Math.sign(state.deployGoal - state.deploy);
    state.deploy = THREE.MathUtils.clamp(state.deploy + dir * step, 0, 1);
    if (dir === 0 || state.deploy === state.deployGoal) deployAnim = false;
    applyDeploy();
  }
  if (controls.update(dt)) dirty = true;
  if (!dirty || !current) return;
  dirty = false;
  fitFrustums();
  composer.render(dt);
});

resize();
(async () => {
  try {
    manifest = await (await fetch(`${BASE}models/ships.json`)).json();
  } catch (err) {
    $('load-msg').textContent = 'Could not load models/ships.json. Run tools/export_all.sh to export the ships.';
    throw err;
  }
  const want = new URLSearchParams(location.search).get('ship');
  await showShip(want ?? manifest.ships[0].key);
})();

// handy when poking at the scene from the console
window.sarissa = { scene, camera, controls, renderer, composer, sky, plume, ships, state, sun, gtao, bloom, invalidate, goToView, showVariant, showShip,
  get manifest() { return manifest; }, get views() { return variantDef?.views ?? []; } };
if (import.meta.env.DEV) {
  // `await sarissa.shot('name')` renders the current view and saves it to viz/shots/name.png (dev server only)
  window.sarissa.shot = async (name, viewName) => {
    if (viewName) goToView(variantDef.views.find((v) => v.name === viewName), true);
    fitFrustums();
    composer.render(0);
    const blob = await new Promise((r) => canvas.toBlob(r, 'image/png'));
    await fetch(`/__shot?name=${encodeURIComponent(name)}`, { method: 'POST', body: blob });
    return `${name}: ${canvas.width}x${canvas.height}`;
  };
}

