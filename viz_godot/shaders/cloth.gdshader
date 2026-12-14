// Beta cloth blankets: matt white fabric, quilted.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_base : source_color = vec3(0.74, 0.74, 0.71);
uniform float u_rough : hint_range(0.0, 1.0) = 0.86;
uniform float u_quilt = 0.26;           // quilt spacing, metres
uniform mat3 u_quilt_rot = mat3(1.0);   // turns the quilting off the ship's axes

// `foot` widens the stitched groove to at least a pixel and makes it shallower to match, so a seam
// thinner than a pixel becomes a faint line instead of a row of dots.
float quilt_height(vec3 p, float foot) {
	vec3 q = u_quilt_rot * p + vec3(0.11, 0.07, 0.19);
	vec3 d = (0.5 - abs(fract(q / u_quilt) - 0.5)) * u_quilt;   // distance to the nearest seam plane on each axis
	float m = min(d.x, min(d.y, d.z));
	float groove = max(0.012, foot);
	return 0.016 * smoothstep(0.0, 0.11, m) - 0.004 * (0.012 / groove) * (1.0 - smoothstep(0.0, groove, m));
}

void fragment() {
	float r1 = h11(v_rnd * 127.1 + 0.37);
	vec3 p = v_pos;
	float foot = length(fwidth(p));
	vec3 geo_normal = NORMAL;
	float fade = 1.0 - smoothstep(0.15, 0.7, foot / u_quilt * 3.0);
	float q0 = fade > 0.0 ? quilt_height(p, foot) : 0.0;

	vec3 col = u_base * (1.0 + 0.08 * (r1 - 0.5) + 0.10 * (fbm3(p * 2.1 + 3.0, foot * 2.1) - 0.5));
	col *= mix(0.93, 0.80 + 12.5 * (q0 + 0.004), fade);
	ALBEDO = col;
	ROUGHNESS = u_rough;
	METALLIC = 0.0;

	if (fade > 0.0) {
		float qx = quilt_height(p + dFdx(p), foot);
		float qy = quilt_height(p + dFdy(p), foot);
		NORMAL = bump(VERTEX, geo_normal, vec2(qx - q0, qy - q0) * fade, FRONT_FACING);
	}
}
