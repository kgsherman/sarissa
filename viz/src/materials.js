// Materials for the viewer.
//
// The ship's Cycles materials are procedural node trees, which glTF cannot carry. The exporter instead
// writes each material's parameters to materials.json, and this file rebuilds a real-time version of
// each one: a MeshStandardMaterial with extra GLSL patched in for per-plate variation, discolouration,
// foil crinkle, quilting, tile joints, hazard stripes and the radiator heat glow.
//
// Every mesh carries an `_island` vertex attribute (one random number per connected piece of geometry),
// so each plate, bolt and fitting can differ from its neighbours without any textures or UVs.
//
// Two rules keep the result steady when the camera moves:
//   * that random number is passed to the fragment shader `flat`. Interpolated, it picks up rounding
//     differences from pixel to pixel, and the hash turns those into speckle that changes every frame;
//   * every pattern is given the size of the pixel on the surface (`sFoot`) and fades to its average
//     before its detail gets smaller than about two pixels.
import * as THREE from 'three';

const NOISE = /* glsl */ `
float sH11(float n) { return fract(sin(n * 12.9898) * 43758.5453); }
float sH31(vec3 p3) { p3 = fract(p3 * 0.1031); p3 += dot(p3, p3.zyx + 31.32); return fract((p3.x + p3.y) * p3.z); }
float sNoise(vec3 x) {
  vec3 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(sH31(i), sH31(i + vec3(1, 0, 0)), f.x), mix(sH31(i + vec3(0, 1, 0)), sH31(i + vec3(1, 1, 0)), f.x), f.y),
             mix(mix(sH31(i + vec3(0, 0, 1)), sH31(i + vec3(1, 0, 1)), f.x), mix(sH31(i + vec3(0, 1, 1)), sH31(i + vec3(1, 1, 1)), f.x), f.y), f.z);
}
// How much of a noise survives when a pixel covers that many of its cells: all of it below a quarter
// of a cell, none from 0.7 of a cell up.
float sKeep(float cells) { return 1.0 - smoothstep(0.25, 0.7, cells); }
// Value noise that fades to its average as its cells shrink toward the pixel size.
float sNoiseF(vec3 x, float cells) {
  float k = sKeep(cells);
  return k > 0.0 ? mix(0.5, sNoise(x), k) : 0.5;
}
// Three octaves, 0..1. The second argument is how many cells of the first octave a pixel covers; each octave
// fades out on its own, so the finest detail goes first.
float sFbm(vec3 p, float cells) {
  float s = 0.5 * sNoiseF(p, cells);
  s += 0.25 * sNoiseF(p * 2.03 + 11.7, cells * 2.03);
  s += 0.125 * sNoiseF(p * 4.09 + 23.1, cells * 4.09);
  return s / 0.875;
}
// Bump mapping from a height in metres, using screen-space differences of the surface position.
vec3 sPerturb(vec3 surfPos, vec3 surfNorm, vec2 dHdxy, float faceDir) {
  vec3 sigX = dFdx(surfPos), sigY = dFdy(surfPos);
  vec3 r1 = cross(sigY, surfNorm), r2 = cross(surfNorm, sigX);
  float det = dot(sigX, r1) * faceDir;
  vec3 grad = sign(det) * (dHdxy.x * r1 + dHdxy.y * r2);
  return normalize(abs(det) * surfNorm - grad);
}
`;

const VERT_HEAD = /* glsl */ `
attribute float _island;
#ifdef USE_INSTANCING
attribute float aInst;
#endif
varying vec3 vObjPos;
varying vec3 vObjN;
varying vec3 vShipPos;
flat varying float vRnd;
`;
const VERT_BEGIN = /* glsl */ `
vObjPos = position;
vObjN = normal;
vRnd = _island;
#ifdef USE_INSTANCING
vRnd = fract(_island + aInst);
#endif
`;
const VERT_PROJECT = /* glsl */ `
{
  vec4 sp = vec4(transformed, 1.0);
  #ifdef USE_INSTANCING
  sp = instanceMatrix * sp;
  #endif
  vShipPos = (modelMatrix * sp).xyz;
}
`;

const FRAG_HEAD = /* glsl */ `
varying vec3 vObjPos;
varying vec3 vObjN;
varying vec3 vShipPos;
flat varying float vRnd;
uniform float uVar, uTintAmt, uBlotchAmt, uBlotchStretch, uMottle, uSmudge, uRvar, uGrain, uGrainStretch, uBands;
uniform vec3 uTint, uBlotch;
uniform float uCrinkle, uScale, uDark;
uniform float uQuilt;
uniform mat3 uQuiltRot;
uniform float uPeriod, uWidth, uTileVar;
uniform vec3 uC1, uC2;
uniform float uTroot, uTtip, uStrength, uGlow, uFins;
${NOISE}
float sCrinkle(vec3 p) {
  float c = abs(sNoise(p) - 0.5) * 2.0;
  c += 0.5 * abs(sNoise(p * 2.13 + 3.7) - 0.5) * 2.0;
  return c / 1.5;
}
// The pixel size widens the stitched groove to at least a pixel and makes it shallower to match, so a seam
// thinner than a pixel becomes a faint line instead of a row of dots.
float sQuiltH(vec3 p, float foot) {
  vec3 q = uQuiltRot * p + vec3(0.11, 0.07, 0.19);
  vec3 d = (0.5 - abs(fract(q / uQuilt) - 0.5)) * uQuilt;        // distance to the nearest seam plane on each axis
  float m = min(d.x, min(d.y, d.z));
  float groove = max(0.012, foot);
  return 0.016 * smoothstep(0.0, 0.11, m) - 0.004 * (0.012 / groove) * (1.0 - smoothstep(0.0, groove, m));
}
`;

// Code inserted after the named chunk of the standard fragment shader, per material kind.
const COMMON_LOCALS = /* glsl */ `
float sR1 = sH11(vRnd * 127.1 + 0.37), sR2 = sH11(vRnd * 269.5 + 1.91);
vec3 sP = vObjPos;
float sFoot = length(fwidth(sP));
vec3 sCol = diffuseColor.rgb;
`;

const KINDS = {
  layered: {
    color: COMMON_LOCALS + /* glsl */ `
sCol *= 1.0 + uVar * (sR1 * 2.0 - 1.0) * 1.5;
sCol = mix(sCol, uTint * (1.0 + uVar * (sR1 * 2.0 - 1.0)), uTintAmt * sR2 * sR2 * 0.85);
float sBl = smoothstep(0.50, 0.76, sFbm(sP * vec3(0.55 / uBlotchStretch, 0.55, 0.55) + sR1 * 13.0, sFoot * 0.55));
sCol = mix(sCol, uBlotch, sBl * uBlotchAmt * 0.55);
sCol *= 1.0 + uMottle * (sFbm(sP * 2.7 + 5.0, sFoot * 2.7) - 0.5) * 2.6;
// The banding runs along the ship, so only its width across the grain matters.
float sBdKeep = sKeep(length(fwidth(sP.yz)) * 26.0 * 1.2);
float sBd = sBdKeep > 0.0 ? (sNoise(vec3(sR1 * 40.0, sP.y * 26.0, sP.z * 26.0)) - 0.5) * sBdKeep : 0.0;
sCol *= 1.0 + uBands * sBd * 2.2;
diffuseColor.rgb = sCol;
`,
    rough: /* glsl */ `
roughnessFactor = clamp(roughnessFactor + uSmudge * (sFbm(sP * 1.3 + 17.0, sFoot * 1.3) - 0.5) * 2.2 + uRvar * (sR2 - 0.5) * 2.0
                        + uBands * sBd * 1.2, 0.05, 1.0);
// Small glossy parts (bolts, fittings) a pixel or less across would sparkle; widen their highlight with distance.
roughnessFactor = max(roughnessFactor, min(0.5, sFoot * 14.0));
`,
    normal: /* glsl */ `
float sGf = 1.0 - smoothstep(0.12, 0.55, sFoot * 80.0);
if (sGf > 0.0 && uGrain > 0.0) {
  vec3 gp = sP * vec3(80.0 / uGrainStretch, 80.0, 80.0);
  float g0 = sNoise(gp), gx = sNoise(gp + dFdx(gp)), gy = sNoise(gp + dFdy(gp));
  normal = sPerturb(-vViewPosition, normal, vec2(gx - g0, gy - g0) * uGrain * 0.0016 * sGf, faceDirection);
}
`,
  },
  mli: {
    color: COMMON_LOCALS + /* glsl */ `
float sCf = 7.0 * uScale;
vec3 sCp = sP * sCf + sR1 * 31.0;
// Crinkles are creased, so they hold detail well below their cell size: they have to be gone by the
// time a pixel covers 0.4 of a cell. From there the foil is plain and a little rougher.
float sCfade = 1.0 - smoothstep(0.1, 0.4, sFoot * sCf);
float sC0 = sCfade > 0.0 ? sCrinkle(sCp) : 0.35;
sCol *= 1.0 + 0.10 * (sR1 - 0.5);
sCol *= mix(1.0 - uDark * 0.35, 1.0 - uDark * (1.0 - sC0), sCfade);
diffuseColor.rgb = sCol;
`,
    rough: /* glsl */ `
roughnessFactor = mix(min(1.0, roughnessFactor + 0.22 * uCrinkle), roughnessFactor + 0.05 * (sC0 - 0.5), sCfade);
`,
    normal: /* glsl */ `
if (sCfade > 0.0) {
  float cx = sCrinkle(sCp + dFdx(sCp)), cy = sCrinkle(sCp + dFdy(sCp));
  normal = sPerturb(-vViewPosition, normal, vec2(cx - sC0, cy - sC0) * (uCrinkle * 0.055 / sCf) * sCfade, faceDirection);
}
`,
  },
  cloth: {
    color: COMMON_LOCALS + /* glsl */ `
float sQfade = 1.0 - smoothstep(0.15, 0.7, sFoot / uQuilt * 3.0);
float sQ0 = sQfade > 0.0 ? sQuiltH(sP, sFoot) : 0.0;
sCol *= 1.0 + 0.08 * (sR1 - 0.5) + 0.10 * (sFbm(sP * 2.1 + 3.0, sFoot * 2.1) - 0.5);
sCol *= mix(0.93, 0.80 + 12.5 * (sQ0 + 0.004), sQfade);
diffuseColor.rgb = sCol;
`,
    normal: /* glsl */ `
if (sQfade > 0.0) {
  float qx = sQuiltH(sP + dFdx(sP), sFoot), qy = sQuiltH(sP + dFdy(sP), sFoot);
  normal = sPerturb(-vViewPosition, normal, vec2(qx - sQ0, qy - sQ0) * sQfade, faceDirection);
}
`,
  },
  carbon: {
    color: COMMON_LOCALS + /* glsl */ `
float sWfade = 1.0 - smoothstep(0.1, 0.35, sFoot * 45.0);
float sW = 0.5;
if (sWfade > 0.0) {
  // a square wave across the tows, with its edges softened over one pixel
  vec3 sWp = sP * 45.0;
  float sWu = fract((sWp.x + sWp.y + sWp.z) * 0.5 + floor(sWp.x - sWp.y) * 0.25) - 0.5;
  float sWe = min(abs(sWu), 0.5 - abs(sWu)) * sign(sWu);
  sW = clamp(0.5 + sWe / max(fwidth((sWp.x + sWp.y + sWp.z) * 0.5), 1e-4), 0.0, 1.0);
}
sCol *= 1.0 + 0.2 * (sR1 - 0.5);
sCol *= mix(1.0, mix(0.72, 1.3, sW), sWfade);
diffuseColor.rgb = sCol;
`,
    rough: /* glsl */ `
roughnessFactor = clamp(roughnessFactor + (sW - 0.5) * 0.16 * sWfade + 0.1 * (sFbm(sP * 1.7, sFoot * 1.7) - 0.5), 0.05, 1.0);
`,
  },
  hot: {
    color: COMMON_LOCALS + /* glsl */ `
float sBig = sFbm(sP * 0.6 + sR1 * 7.0, sFoot * 0.6);
sCol *= 0.85 + 0.3 * sNoiseF(sP * 60.0, sFoot * 60.0);
sCol = mix(sCol, vec3(0.07, 0.068, 0.065), smoothstep(0.5, 0.85, sBig));
diffuseColor.rgb = sCol;
`,
    emissive: /* glsl */ `
{
  float u = clamp((abs(vShipPos.z) - 2.0) / 12.5, 0.0, 1.0);          // 0 at the wing root, 1 at the tip
  float temp = mix(uTroot, uTtip, u);
  float k = pow(mix(1.0, 0.28, u), 2.0) * mix(0.82, 1.12, sR2);
  if (uFins > 0.5) {
    // Bright at each heat pipe, dimmer between. From far away the stripes are narrower than a pixel
    // and would beat against the pixel grid, so they blend into their average brightness.
    float stripes = 1.0 - smoothstep(0.2, 0.5, fwidth(sP.x) / 0.22);
    float fr = fract((sP.x + 2.09) / 0.22);
    float dip = pow((0.5 - abs(fr - 0.5)) * 2.0, 1.3);                  // 0 at a heat pipe, 1 midway between two
    temp *= mix(0.9391, mix(1.0, 0.86, dip), stripes);
    k *= mix(0.6159, pow(mix(1.0, 0.80, dip), 6.0), stripes);
  }
  vec3 bb = vec3(4.3, mix(0.04, 0.42, clamp((temp - 1000.0) / 400.0, 0.0, 1.0)), 0.0);   // black body, 1000 to 1400 K
  totalEmissiveRadiance += bb * k * uStrength * uGlow * mix(0.78, 1.12, smoothstep(0.2, 0.8, sBig));
}
`,
  },
  tile: {
    color: COMMON_LOCALS + /* glsl */ `
vec3 sTq = sP / uPeriod;
vec3 sTj = 0.5 - abs(fract(sTq) - 0.5);                                 // 0 on a joint, per axis
vec3 sAn = abs(vObjN);
float sJ = (sAn.x > sAn.y && sAn.x > sAn.z) ? min(sTj.y, sTj.z) : (sAn.y > sAn.z ? min(sTj.x, sTj.z) : min(sTj.x, sTj.y));
float sTfade = 1.0 - smoothstep(0.2, 0.9, sFoot / uPeriod * 3.0);
sCol *= 1.0 + uTileVar * (sH31(floor(sTq) + 0.5) - 0.5) * 2.4 * sTfade;
// A joint thinner than a pixel is drawn a pixel wide and fainter, so it stays a line.
float sJw = max(uWidth, sFoot * 0.75);
sCol *= 1.0 - 0.7 * (uWidth / sJw) * (1.0 - smoothstep(0.0, sJw / uPeriod, sJ)) * sTfade;
diffuseColor.rgb = sCol;
`,
  },
  stripes: {
    color: COMMON_LOCALS + /* glsl */ `
float sSv = (sP.x + sP.y - sP.z) / uPeriod;
float sSw = max(fwidth(sSv) * 2.0, 1e-4);
float sSt = abs(fract(sSv) - 0.5) * 2.0;
// stripes narrower than two pixels blend to the average of the two colours
sCol = mix(uC2, uC1, mix(0.5, smoothstep(0.5 - sSw, 0.5 + sSw, sSt), 1.0 - smoothstep(0.5, 1.0, sSw)));
sCol *= 0.86 + 0.24 * sFbm(sP * 3.0, sFoot * 3.0);
float sChip = smoothstep(0.62, 0.72, sFbm(sP * 30.0, sFoot * 30.0));
sCol = mix(sCol, vec3(0.42, 0.42, 0.43), sChip * 0.85);
diffuseColor.rgb = sCol;
`,
    metal: /* glsl */ `
metalnessFactor = sChip * 0.8;
`,
  },
};

const DEFAULT_UNIFORMS = {
  uVar: 0.05, uTintAmt: 0, uBlotchAmt: 0, uBlotchStretch: 1, uMottle: 0.05, uSmudge: 0.08, uRvar: 0.05,
  uGrain: 0.05, uGrainStretch: 1, uBands: 0, uTint: [1, 1, 1], uBlotch: [0.5, 0.5, 0.5],
  uCrinkle: 0.75, uScale: 1, uDark: 0.25, uQuilt: 0.26, uPeriod: 0.3, uWidth: 0.006, uTileVar: 0.12,
  uC1: [1, 1, 1], uC2: [0, 0, 0], uTroot: 1250, uTtip: 1000, uStrength: 0.06, uFins: 0,
};

function patch(material, kind, values, shared) {
  const hooks = KINDS[kind];
  const uniforms = { uGlow: shared.uGlow, uQuiltRot: { value: shared.quiltRot } };
  for (const [k, d] of Object.entries(DEFAULT_UNIFORMS)) {
    const v = values[k] ?? d;
    uniforms[k] = { value: Array.isArray(v) ? new THREE.Vector3(v[0], v[1], v[2]) : v };
  }
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>\n' + VERT_HEAD)
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VERT_BEGIN)
      .replace('#include <project_vertex>', '#include <project_vertex>\n' + VERT_PROJECT);
    let fs = shader.fragmentShader.replace('#include <common>', '#include <common>\n' + FRAG_HEAD);
    const add = (chunk, code) => { if (code) fs = fs.replace(`#include <${chunk}>`, `#include <${chunk}>\n${code}`); };
    add('color_fragment', hooks.color);
    add('roughnessmap_fragment', hooks.rough);
    add('metalnessmap_fragment', hooks.metal);
    add('normal_fragment_maps', hooks.normal);
    add('emissivemap_fragment', hooks.emissive);
    shader.fragmentShader = fs;
  };
  material.customProgramCacheKey = () => 'sarissa-' + kind;     // parameters are uniforms, so one program per kind
}

const rgb = (c, fallback) => {
  const v = c ?? fallback;
  return new THREE.Color().setRGB(v[0], v[1], v[2]);            // values are scene-linear, as in Blender
};

function build(name, p, shared) {
  const kind = p?.kind ?? 'flat';
  let m;
  switch (kind) {
    case 'layered':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: p.metal ?? 0, roughness: p.rough ?? 0.5 });
      patch(m, 'layered', {
        uVar: p.var, uTint: p.tint ?? p.base, uTintAmt: p.tint ? (p.tint_amt ?? 0) : 0,
        uBlotch: p.blotch ?? p.base, uBlotchAmt: p.blotch ? (p.blotch_amt ?? 0) : 0, uBlotchStretch: p.blotch_stretch,
        uMottle: p.mottle, uSmudge: p.smudge, uRvar: p.rvar, uGrain: p.grain, uGrainStretch: p.grain_stretch, uBands: p.bands,
      }, shared);
      break;
    case 'mli':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: p.metal ?? 1, roughness: p.rough ?? 0.22 });
      patch(m, 'mli', { uCrinkle: p.crinkle, uScale: p.scale, uDark: p.dark }, shared);
      break;
    case 'cloth':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base, [0.74, 0.74, 0.71]), metalness: 0, roughness: 0.86 });
      patch(m, 'cloth', { uQuilt: p.quilt }, shared);
      break;
    case 'carbon':
      m = new THREE.MeshStandardMaterial({ color: rgb(null, [0.022, 0.022, 0.025]), metalness: 0, roughness: 0.36 });
      patch(m, 'carbon', {}, shared);
      break;
    case 'hot':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: 0, roughness: p.rough ?? 0.72 });
      patch(m, 'hot', { uTroot: p.t_root, uTtip: p.t_tip, uStrength: p.strength, uFins: p.fins ? 1 : 0 }, shared);
      break;
    case 'tile':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: p.metal ?? 0, roughness: p.rough ?? 0.6 });
      patch(m, 'tile', { uPeriod: p.period, uWidth: p.width, uTileVar: p.tile_var }, shared);
      break;
    case 'stripes':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.c1), metalness: 0, roughness: 0.55 });
      patch(m, 'stripes', { uC1: p.c1, uC2: p.c2, uPeriod: p.period ?? 0.3 }, shared);
      break;
    case 'glass':
      m = new THREE.MeshPhysicalMaterial({
        color: rgb(p.base, [0.004, 0.004, 0.006]), metalness: 0, roughness: 0.04, clearcoat: 1, clearcoatRoughness: 0.03,
        ...(p.film ? { iridescence: 1, iridescenceIOR: 1.7, iridescenceThicknessRange: [p.film, p.film] } : {}),
      });
      break;
    case 'mirror':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: 1, roughness: 0.03 });
      break;
    case 'stencil':
      m = new THREE.MeshStandardMaterial({ color: rgb(p.base), metalness: 0, roughness: 0.6 });
      break;
    default: {
      m = new THREE.MeshStandardMaterial({ color: rgb(p?.base, [0.5, 0.5, 0.5]), metalness: p?.metal ?? 0, roughness: p?.rough ?? 0.6 });
      if (p?.emit) {
        m.emissive = rgb(p.emit);
        m.emissiveIntensity = p.emit_strength ?? 1;
      }
    }
  }
  m.name = name;
  m.userData.kind = kind;
  return m;
}

/** Builds every material named in materials.json. Returns { get(name), shared }. */
export function createMaterialLibrary(params) {
  const quilt = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(0.62, 0.71, 0.55));
  const shared = { uGlow: { value: 1.25 }, quiltRot: new THREE.Matrix3().setFromMatrix4(quilt) };
  const cache = new Map();
  return {
    shared,
    get(name) {
      if (!cache.has(name)) cache.set(name, build(name, params[name], shared));
      return cache.get(name);
    },
  };
}
