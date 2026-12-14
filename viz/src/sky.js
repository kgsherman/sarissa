// Low Earth orbit backdrop: a procedural Earth ray-traced in the fragment shader (ocean, land, cloud decks,
// atmospheric limb), ported from the Cycles world shader the stills were rendered with. The same shader
// also lights the ship: it is rendered into a small cube map that becomes the scene's environment, which
// is where the blue earthshine on the undersides comes from.
import * as THREE from 'three';

const FRAG = /* glsl */ `
precision highp float;
varying vec3 vDir;
uniform vec3 uNadir;      // unit vector toward the centre of the Earth
uniform vec3 uSun;        // unit vector toward the sun
uniform float uE;         // sun irradiance / pi
uniform float uEarth;     // 1 = draw the Earth, 0 = empty space
uniform float uFill;      // extra soft light toward the sun, for the environment map only
uniform float uDisc;      // draw the sun's disc

vec3 h33(vec3 p3) {
  p3 = fract(p3 * vec3(0.1031, 0.1030, 0.0973));
  p3 += dot(p3, p3.yxz + 33.33);
  return fract((p3.xxy + p3.yxx) * p3.zyx) * 2.0 - 1.0;
}
float gnoise(vec3 p) {
  vec3 i = floor(p), f = fract(p);
  vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
  return mix(mix(mix(dot(h33(i), f), dot(h33(i + vec3(1, 0, 0)), f - vec3(1, 0, 0)), u.x),
                 mix(dot(h33(i + vec3(0, 1, 0)), f - vec3(0, 1, 0)), dot(h33(i + vec3(1, 1, 0)), f - vec3(1, 1, 0)), u.x), u.y),
             mix(mix(dot(h33(i + vec3(0, 0, 1)), f - vec3(0, 0, 1)), dot(h33(i + vec3(1, 0, 1)), f - vec3(1, 0, 1)), u.x),
                 mix(dot(h33(i + vec3(0, 1, 1)), f - vec3(0, 1, 1)), dot(h33(i + vec3(1, 1, 1)), f - vec3(1, 1, 1)), u.x), u.y), u.z);
}
// Fractal noise in 0..1, centred on 0.5.
float fbm(vec3 p, int oct, float rough) {
  float a = 1.0, s = 0.0, n = 0.0;
  for (int i = 0; i < 8; i++) {
    if (i >= oct) break;
    s += a * gnoise(p);
    n += a;
    p = p * 2.0 + 17.3;
    a *= rough;
  }
  return 0.5 + 0.85 * s / n;
}

void main() {
  vec3 d = normalize(vDir);
  const float R = 6371.0, H = 6791.0;        // Earth radius and orbit radius, km (420 km altitude)
  vec3 C = uNadir * H;
  float b = dot(d, C);
  float disc = b * b - (H * H - R * R);
  vec3 col = vec3(0.0);
  if (uEarth > 0.5) {
    if (b > 0.0 && disc > 0.0) {
      float t = b - sqrt(disc);
      vec3 P = d * t - C;
      vec3 Nn = P / R;
      float ndl = dot(Nn, uSun);
      float day = smoothstep(-0.06, 0.28, ndl);
      float irr = max(ndl, 0.0) * uE;
      float mu = -dot(Nn, d);
      vec3 q = vec3(Nn.x * 0.36 + Nn.y * 0.48 - Nn.z * 0.80, -Nn.x * 0.80 + Nn.y * 0.60, Nn.x * 0.48 + Nn.y * 0.64 + Nn.z * 0.60);
      // Continents come from unit-sphere coordinates; coastlines and ground texture from a local frame
      // measured in units of 100 km, which keeps float precision for kilometre-scale detail.
      vec3 ql = (P + uNadir * R) * 0.01;
      float fine = fbm(ql * 1.3 + 9.0, 6, 0.62) - 0.5;
      float land = smoothstep(0.566, 0.576, fbm(q * 1.7, 7, 0.56) + fine * 0.11);
      float veg = fbm(q * 6.0 + 3.0, 4, 0.6) + fine * 0.5;
      vec3 landCol = mix(vec3(0.045, 0.07, 0.025), vec3(0.24, 0.18, 0.10), smoothstep(0.35, 0.65, veg));
      landCol *= 0.8 + 0.5 * fbm(ql * 5.0, 4, 0.6);
      vec3 oceanCol = mix(vec3(0.004, 0.015, 0.05), vec3(0.007, 0.028, 0.075), smoothstep(0.3, 0.7, fbm(q * 9.0, 2, 0.5)));
      vec3 surf = mix(oceanCol, landCol, land);
      // clouds: broad coverage from unit-sphere coordinates, structure from the local frame
      vec3 w = vec3(fbm(ql * 0.35, 2, 0.5), fbm(ql * 0.35 + 31.0, 2, 0.5), fbm(ql * 0.35 + 67.0, 2, 0.5));
      vec3 qw = ql + w * 1.6;
      float cov = fbm(qw * 0.28, 6, 0.6) * 0.62 + fbm(qw * 2.6, 5, 0.66) * 0.26 + (fbm(q * 2.2, 3, 0.5) - 0.5) * 0.5;
      float cloud = smoothstep(0.455, 0.60, cov);
      float thick = mix(0.50, 0.88, smoothstep(0.50, 0.78, cov));
      surf = mix(surf, vec3(thick), cloud);
      vec3 lit = surf * irr;
      // atmosphere: a blue veil that thickens toward the limb
      float haze = pow(1.0 - max(mu, 0.0), 3.0);
      float veil = 0.03 + haze * 0.5;
      lit = mix(lit, vec3(0.30, 0.52, 1.0) * day * uE * 0.5, haze * 0.5);
      col = lit + vec3(0.20, 0.42, 1.0) * veil * day * uE;
    } else if (b > 0.0) {
      // thin glowing limb just above the horizon
      float alt = sqrt(max(H * H - b * b, 0.0)) - R;
      float glow = min(exp(-alt / 14.0), 1.0);
      vec3 Tn = normalize(d * b - C);
      float dayT = smoothstep(-0.06, 0.28, dot(Tn, uSun));
      col = vec3(0.16, 0.38, 1.0) * glow * dayT * uE * 0.55;
    }
  }
  float sd = dot(d, uSun);
  col += uFill * vec3(1.0, 0.97, 0.92) * pow(max(sd * 0.5 + 0.5, 0.0), 3.0);
  col += uDisc * vec3(1.0, 0.96, 0.9) * 400.0 * smoothstep(0.99996, 0.99999, sd);
  gl_FragColor = vec4(col, 1.0);
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}
`;

// Backdrop: follows the camera's rotation only, drawn behind everything.
const VERT_BACKDROP = /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = position;
  vec4 p = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.0);
  gl_Position = p.xyww;
}
`;
const VERT_PLAIN = /* glsl */ `
varying vec3 vDir;
void main() {
  vDir = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
}
`;

export function createSky(renderer, sunDir, sunIrradiance) {
  const uniforms = () => ({
    uNadir: { value: new THREE.Vector3(0, -1, 0) },
    uSun: { value: sunDir.clone().normalize() },
    uE: { value: sunIrradiance / Math.PI },
    uEarth: { value: 1 },
    uFill: { value: 0 },
    uDisc: { value: 1 },
  });
  const geo = new THREE.IcosahedronGeometry(1, 4);
  const backdropMat = new THREE.ShaderMaterial({
    uniforms: uniforms(), vertexShader: VERT_BACKDROP, fragmentShader: FRAG,
    side: THREE.BackSide, depthTest: false, depthWrite: false,
  });
  const backdrop = new THREE.Mesh(geo, backdropMat);
  backdrop.frustumCulled = false;
  backdrop.renderOrder = -1000;
  backdrop.name = 'Sky';

  // Environment light: the same sky, plus a soft glow toward the sun that stands in for light
  // bounced between sunlit parts of the ship, so polished metal does not go black.
  const envMat = new THREE.ShaderMaterial({ uniforms: uniforms(), vertexShader: VERT_PLAIN, fragmentShader: FRAG, side: THREE.BackSide });
  envMat.uniforms.uDisc.value = 0;
  const envScene = new THREE.Scene();
  const envMesh = new THREE.Mesh(geo, envMat);
  envMesh.scale.setScalar(50);
  envScene.add(envMesh);
  const pmrem = new THREE.PMREMGenerator(renderer);
  let envTarget = null;

  function bake(earthOn) {
    envMat.uniforms.uEarth.value = earthOn ? 1 : 0;
    envMat.uniforms.uFill.value = earthOn ? 0.16 : 0.2;
    backdropMat.uniforms.uEarth.value = earthOn ? 1 : 0;
    const old = envTarget;
    envTarget = pmrem.fromScene(envScene, 0, 1, 200);
    if (old) old.dispose();
    return envTarget.texture;
  }
  return { backdrop, bake };
}
