// Carbon-fibre composite with a twill weave.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_base : source_color = vec3(0.022, 0.022, 0.025);
uniform float u_rough : hint_range(0.0, 1.0) = 0.36;

void fragment() {
	float r1 = h11(v_rnd * 127.1 + 0.37);
	vec3 p = v_pos;
	float foot = length(fwidth(p));
	float fade = 1.0 - smoothstep(0.1, 0.35, foot * 45.0);
	float w = 0.5;
	if (fade > 0.0) {
		vec3 wp = p * 45.0;
		// a square wave across the tows, with its edges softened over one pixel
		float x = (wp.x + wp.y + wp.z) * 0.5 + floor(wp.x - wp.y) * 0.25;
		float u = fract(x) - 0.5;
		float edge = min(abs(u), 0.5 - abs(u)) * sign(u);
		w = clamp(0.5 + edge / max(fwidth((wp.x + wp.y + wp.z) * 0.5), 1e-4), 0.0, 1.0);
	}

	vec3 col = u_base * (1.0 + 0.2 * (r1 - 0.5));
	col *= mix(1.0, mix(0.72, 1.3, w), fade);
	ALBEDO = col;
	float rough = clamp(u_rough + (w - 0.5) * 0.16 * fade + 0.1 * (fbm3(p * 1.7, foot * 1.7) - 0.5), 0.05, 1.0);
	ROUGHNESS = steady_roughness(rough, NORMAL);
	METALLIC = 0.0;
}
