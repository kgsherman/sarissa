// Shared by the ship's surface shaders.
//
// The ship has no textures and no UV layout. Each connected piece of geometry (a plate, a bolt, a
// fitting) carries one random number instead, stored in UV.x by the Blender exporter, and the
// patterns are computed from the position on the surface.
//
// Two rules keep the result steady when the camera moves:
//   * the random number is passed `flat`. Interpolated, it picks up rounding differences from pixel
//     to pixel, and the hash below turns those into speckle that changes every frame;
//   * every pattern is given the size of the pixel on the surface (`foot`) and fades to its average
//     before its detail gets smaller than about two pixels.

varying vec3 v_pos;        // position in the mesh's own space (ship space for the merged static parts)
varying vec3 v_nrm;        // normal in that space
varying vec3 v_ship;       // position in ship space
varying flat float v_rnd;  // the piece's random number, shifted for each MultiMesh instance

void vertex() {
	v_pos = VERTEX;
	v_nrm = NORMAL;
	v_rnd = fract(UV.x + INSTANCE_CUSTOM.x);
	v_ship = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float h11(float n) {
	return fract(sin(n * 12.9898) * 43758.5453);
}

float h31(vec3 p) {
	p = fract(p * 0.1031);
	p += dot(p, p.zyx + 31.32);
	return fract((p.x + p.y) * p.z);
}

// Value noise, 0..1, average 0.5. One cell per unit.
float vnoise(vec3 x) {
	vec3 i = floor(x);
	vec3 f = fract(x);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(mix(h31(i), h31(i + vec3(1.0, 0.0, 0.0)), f.x), mix(h31(i + vec3(0.0, 1.0, 0.0)), h31(i + vec3(1.0, 1.0, 0.0)), f.x), f.y),
		mix(mix(h31(i + vec3(0.0, 0.0, 1.0)), h31(i + vec3(1.0, 0.0, 1.0)), f.x), mix(h31(i + vec3(0.0, 1.0, 1.0)), h31(i + vec3(1.0, 1.0, 1.0)), f.x), f.y),
		f.z);
}

// How much of a noise survives when a pixel covers `cells` of its cells: all of it below a
// quarter of a cell, none from 0.7 of a cell up.
float keep(float cells) {
	return 1.0 - smoothstep(0.25, 0.7, cells);
}

// Value noise that fades to its average as its cells shrink toward the pixel size.
float vnoise_f(vec3 x, float cells) {
	float k = keep(cells);
	return k > 0.0 ? mix(0.5, vnoise(x), k) : 0.5;
}

// Three octaves of noise, 0..1. `cells` is how many cells of the first octave a pixel covers;
// each octave fades out on its own, so the finest detail goes first.
float fbm3(vec3 p, float cells) {
	float s = 0.5 * vnoise_f(p, cells);
	s += 0.25 * vnoise_f(p * 2.03 + 11.7, cells * 2.03);
	s += 0.125 * vnoise_f(p * 4.09 + 23.1, cells * 4.09);
	return s / 0.875;
}

// Bump mapping from a height in metres, using screen-space differences of the view-space position.
// `dh` is the change in height one pixel to the right and one pixel up.
vec3 bump(vec3 surf_pos, vec3 surf_norm, vec2 dh, bool front) {
	vec3 sx = dFdx(surf_pos);
	vec3 sy = dFdy(surf_pos);
	vec3 r1 = cross(sy, surf_norm);
	vec3 r2 = cross(surf_norm, sx);
	float det = dot(sx, r1) * (front ? 1.0 : -1.0);
	vec3 grad = sign(det) * (dh.x * r1 + dh.y * r2);
	return normalize(abs(det) * surf_norm - grad);
}

// Widens the highlight where the surface curves a lot within one pixel (thin pipes, bolts, edges),
// which would otherwise sparkle. `geo_normal` is the un-bumped normal.
float steady_roughness(float roughness, vec3 geo_normal) {
	vec3 d = max(abs(dFdx(geo_normal)), abs(dFdy(geo_normal)));
	return min(1.0, max(roughness, 0.0525) + max(d.x, max(d.y, d.z)));
}
