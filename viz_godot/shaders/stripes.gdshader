// Hazard stripes, with chipped paint showing metal.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_c1 : source_color = vec3(0.78, 0.55, 0.02);
uniform vec3 u_c2 : source_color = vec3(0.02, 0.02, 0.02);
uniform float u_period = 0.3;
uniform float u_rough : hint_range(0.0, 1.0) = 0.55;

void fragment() {
	vec3 p = v_pos;
	float foot = length(fwidth(p));
	float sv = (p.x + p.y - p.z) / u_period;
	float sw = max(fwidth(sv) * 2.0, 1e-4);
	float st = abs(fract(sv) - 0.5) * 2.0;
	// stripes narrower than two pixels blend to the average of the two colours
	vec3 col = mix(u_c2, u_c1, mix(0.5, smoothstep(0.5 - sw, 0.5 + sw, st), 1.0 - smoothstep(0.5, 1.0, sw)));
	col *= 0.86 + 0.24 * fbm3(p * 3.0, foot * 3.0);
	float chip = smoothstep(0.62, 0.72, fbm3(p * 30.0, foot * 30.0));
	ALBEDO = mix(col, vec3(0.42, 0.42, 0.43), chip * 0.85);
	ROUGHNESS = steady_roughness(u_rough, NORMAL);
	METALLIC = chip * 0.8;
}
