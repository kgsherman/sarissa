// Multi-layer insulation foil: metallic, crinkled.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_base : source_color = vec3(0.8);
uniform float u_metal : hint_range(0.0, 1.0) = 1.0;
uniform float u_rough : hint_range(0.0, 1.0) = 0.22;
uniform float u_crinkle = 0.75;         // depth of the crinkles
uniform float u_scale = 1.0;            // crinkles per metre, relative
uniform float u_dark = 0.25;            // darkening in the folds

float crinkle(vec3 p) {
	float c = abs(vnoise(p) - 0.5) * 2.0;
	c += 0.5 * abs(vnoise(p * 2.13 + 3.7) - 0.5) * 2.0;
	return c / 1.5;
}

void fragment() {
	float r1 = h11(v_rnd * 127.1 + 0.37);
	float foot = length(fwidth(v_pos));
	vec3 geo_normal = NORMAL;
	float cf = 7.0 * u_scale;
	vec3 cp = v_pos * cf + r1 * 31.0;
	// Crinkles are creased, so they hold detail well below their cell size: they have to be gone by
	// the time a pixel covers 0.4 of a cell. From there the foil is plain and a little rougher.
	float fade = 1.0 - smoothstep(0.1, 0.4, foot * cf);
	float c0 = fade > 0.0 ? crinkle(cp) : 0.35;

	vec3 col = u_base * (1.0 + 0.10 * (r1 - 0.5));
	col *= mix(1.0 - u_dark * 0.35, 1.0 - u_dark * (1.0 - c0), fade);
	ALBEDO = col;
	float rough = clamp(mix(min(1.0, u_rough + 0.22 * u_crinkle), u_rough + 0.05 * (c0 - 0.5), fade), 0.03, 1.0);
	ROUGHNESS = steady_roughness(rough, geo_normal);
	METALLIC = u_metal;

	if (fade > 0.0) {
		float cx = crinkle(cp + dFdx(cp));
		float cy = crinkle(cp + dFdy(cp));
		NORMAL = bump(VERTEX, geo_normal, vec2(cx - c0, cy - c0) * (u_crinkle * 0.055 / cf) * fade, FRONT_FACING);
	}
}
