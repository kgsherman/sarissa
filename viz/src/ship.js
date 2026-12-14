// Loads one ship GLB and prepares it for fast drawing.
//
// The export keeps Blender's object structure: about 700 mesh objects, many of them copies of the same
// part, and about 550 that move when the radiators fold. Drawn as-is that is nearly 3,000 draw calls,
// so after loading the meshes are regrouped:
//   * parts that never move and exist once are merged into one mesh per material;
//   * parts that share geometry become InstancedMesh, static or re-posed when the animation runs;
//   * the few one-off moving parts (bay doors, turret) are drawn where they are.
// The original node tree is kept, hidden, as the skeleton the animation and the turret controls drive.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

const loader = new GLTFLoader();
loader.setMeshoptDecoder(MeshoptDecoder);

const EMPTY = new THREE.BufferGeometry();
const ATTRS = ['position', 'normal', '_island'];

/** Plain Float32 attributes only, so geometries can be transformed, merged and shared freely. */
function normaliseGeometry(g) {
  for (const name of Object.keys(g.attributes)) {
    if (!ATTRS.includes(name)) g.deleteAttribute(name);
  }
  const n = g.attributes.position.count;
  if (!g.attributes._island) g.setAttribute('_island', new THREE.BufferAttribute(new Float32Array(n), 1));
  if (!g.attributes.normal) g.computeVertexNormals();
  for (const name of ATTRS) {
    const a = g.attributes[name];
    if (a.isInterleavedBufferAttribute || !(a.array instanceof Float32Array) || a.normalized) {
      const out = new Float32Array(a.count * a.itemSize);
      for (let i = 0; i < a.count; i++) for (let k = 0; k < a.itemSize; k++) out[i * a.itemSize + k] = a.getComponent(i, k);
      g.setAttribute(name, new THREE.BufferAttribute(out, a.itemSize));
    }
  }
}

/** `poseable`: names of nodes the viewer may turn (the ship's controls), so their parts stay movable. */
export async function loadShip(url, materials, onProgress, poseable = []) {
  const gltf = await loader.loadAsync(url, (e) => onProgress?.(e.loaded, e.total || e.loaded));
  const root = gltf.scene;
  root.name = 'ShipSkeleton';
  root.updateMatrixWorld(true);

  // ---- animation: one clip, frame 1 = stowed, last frame = deployed -------------------------------------
  const tracks = gltf.animations.flatMap((a) => a.tracks);
  const clip = new THREE.AnimationClip('deploy', -1, tracks);
  const moving = new Set();
  const byName = new Map();
  root.traverse((o) => byName.set(o.name, o));
  let tMin = Infinity, tMax = 0;
  for (const t of tracks) {
    const node = byName.get(THREE.PropertyBinding.parseTrackName(t.name).nodeName);
    if (node) moving.add(node);
    tMin = Math.min(tMin, t.times[0]);
    tMax = Math.max(tMax, t.times[t.times.length - 1]);
  }
  for (const n of poseable) if (byName.has(n)) moving.add(byName.get(n));
  const isDynamic = (o) => {
    for (let p = o; p && p !== root.parent; p = p.parent) if (moving.has(p)) return true;
    return false;
  };
  // The Blender object a mesh belongs to: multi-material objects load as a group of meshes.
  // (GLTFLoader makes a 'Group' for those; Blender empties load as plain Object3D.)
  const ownerName = (mesh) => (mesh.parent && mesh.parent !== root && mesh.parent.type === 'Group' ? mesh.parent.name : mesh.name);

  // ---- regroup ---------------------------------------------------------------------------------------------
  const meshes = [];
  root.traverse((o) => { if (o.isMesh) meshes.push(o); });
  const seen = new Set();
  for (const m of meshes) {
    if (!seen.has(m.geometry)) { normaliseGeometry(m.geometry); seen.add(m.geometry); }
  }
  const groups = new Map();
  for (const m of meshes) {
    const dyn = isDynamic(m);
    const key = `${m.geometry.uuid}|${m.material.name}|${dyn ? 'd' : 's'}`;
    if (!groups.has(key)) groups.set(key, { dyn, items: [] });
    groups.get(key).items.push(m);
  }

  const display = new THREE.Group();
  display.name = 'ShipDisplay';
  const dynamicInstanced = [];
  const pickables = [];
  const toMerge = new Map();          // material name -> [mesh]
  let nInst = 0, nSingles = 0, triangles = 0;

  for (const { dyn, items } of groups.values()) {
    const src = items[0];
    const mat = materials.get(src.material.name);
    triangles += (src.geometry.index ? src.geometry.index.count : src.geometry.attributes.position.count) / 3 * items.length;
    if (items.length >= 2) {
      const g = new THREE.BufferGeometry();             // shares the vertex buffers, owns the per-instance attribute
      g.setIndex(src.geometry.index);
      for (const name of ATTRS) g.setAttribute(name, src.geometry.attributes[name]);
      const rnd = new Float32Array(items.length);
      for (let i = 0; i < items.length; i++) rnd[i] = (Math.sin((i + 1) * 12.9898 + nInst * 78.233) * 43758.5453) % 1;
      for (let i = 0; i < items.length; i++) rnd[i] = Math.abs(rnd[i]);
      g.setAttribute('aInst', new THREE.InstancedBufferAttribute(rnd, 1));
      const im = new THREE.InstancedMesh(g, mat, items.length);
      for (let i = 0; i < items.length; i++) im.setMatrixAt(i, items[i].matrixWorld);
      im.instanceMatrix.needsUpdate = true;
      im.castShadow = im.receiveShadow = true;
      im.userData.nodes = items;
      im.userData.names = items.map(ownerName);
      if (dyn) {
        im.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
        im.frustumCulled = false;
        dynamicInstanced.push(im);
      } else {
        im.computeBoundingSphere();
      }
      display.add(im);
      pickables.push(im);
      for (const it of items) it.visible = false;
      nInst++;
    } else if (!dyn) {
      const list = toMerge.get(src.material.name) ?? [];
      list.push(src);
      toMerge.set(src.material.name, list);
      src.visible = false;
    } else {
      src.material = mat;
      src.castShadow = src.receiveShadow = true;
      src.userData.owner = ownerName(src);
      pickables.push(src);
      nSingles++;
    }
  }

  for (const [matName, list] of toMerge) {
    const geos = [], ranges = [];
    let start = 0;
    for (const m of list) {
      const g = m.geometry.clone();
      g.applyMatrix4(m.matrixWorld);
      geos.push(g);
      ranges.push({ start, count: g.index.count, name: ownerName(m) });
      start += g.index.count;
    }
    const merged = mergeGeometries(geos, false);
    for (const m of list) m.geometry = EMPTY;            // the hidden skeleton no longer needs its own copy
    merged.computeBoundingSphere();
    const mesh = new THREE.Mesh(merged, materials.get(matName));
    mesh.name = 'static:' + matName;
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.userData.ranges = ranges;
    display.add(mesh);
    pickables.push(mesh);
  }

  // ---- animation and posing --------------------------------------------------------------------------------------
  const mixer = new THREE.AnimationMixer(root);
  const action = mixer.clipAction(clip);
  action.play();
  action.paused = true;

  function refresh() {
    root.updateMatrixWorld(true);
    for (const im of dynamicInstanced) {
      const nodes = im.userData.nodes;
      for (let i = 0; i < nodes.length; i++) im.setMatrixAt(i, nodes[i].matrixWorld);
      im.instanceMatrix.needsUpdate = true;
      im.boundingSphere = null;                           // recomputed on the next pick
      im.boundingBox = null;
    }
  }
  /** 0 = radiators stowed, 1 = deployed. */
  function setDeploy(f) {
    if (tracks.length) {                                  // a ship with nothing that folds has no clip
      action.time = tMin + THREE.MathUtils.clamp(f, 0, 1) * (tMax - tMin);
      mixer.update(0);
    }
    refresh();
  }

  const rest = new Map();
  for (const n of poseable) if (byName.has(n)) rest.set(n, byName.get(n).quaternion.clone());
  const qTmp = new THREE.Quaternion(), vTmp = new THREE.Vector3();
  /** Turns a poseable node away from its exported pose: `angle` radians about its own `axis`. */
  function setControl(node, axis, angle) {
    const o = byName.get(node);
    if (!o || !rest.has(node)) return;
    o.quaternion.copy(rest.get(node)).multiply(qTmp.setFromAxisAngle(vTmp.set(axis[0], axis[1], axis[2]).normalize(), angle));
    refresh();
  }

  setDeploy(1);
  const box = new THREE.Box3();
  for (const m of meshes) {
    if (m.geometry === EMPTY) continue;                  // merged parts: their bounds come from `display` below
    if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
    box.union(m.geometry.boundingBox.clone().applyMatrix4(m.matrixWorld));
  }
  for (const c of display.children) {
    if (c.isInstancedMesh) continue;
    c.geometry.computeBoundingBox();
    box.union(c.geometry.boundingBox);
  }

  /** Name of the Blender object under a raycast hit. */
  function nameOfHit(hit) {
    const o = hit.object;
    if (o.isInstancedMesh) return o.userData.names[hit.instanceId];
    if (o.userData.ranges) {
      const i = hit.faceIndex * 3;
      const r = o.userData.ranges;
      let lo = 0, hi = r.length - 1;
      while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (r[mid].start <= i) lo = mid; else hi = mid - 1;
      }
      return r[lo].name;
    }
    return o.userData.owner ?? o.name;
  }

  const stats = { objects: meshes.length, instanced: nInst, merged: toMerge.size, singles: nSingles, triangles: Math.round(triangles) };
  return { root, display, box, pickables, setDeploy, setControl, nameOfHit, stats };
}
