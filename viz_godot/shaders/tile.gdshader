// Tiled faces: the shadow shield and the radar arrays.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_base : source_color = vec3(0.1);
uniform float u_metal : hint_range(0.0, 1.0) = 0.0;
uniform float u_rough : hint_range(0.0, 1.0) = 0.6;
uniform float u_period = 0.3;           // tile size, metres
uniform float u_width = 0.006;          // joint width, metres
uniform float u_tile_var = 0.12;        // shade difference between tiles

void fragment() {
	vec3 p = v_pos;
	float foot = length(fwidth(p));
	vec3 tq = p / u_period;
	vec3 tj = 0.5 - abs(fract(tq) - 0.5);                         // 0 on a joint, per axis
	vec3 an = abs(v_nrm);
	float j = (an.x > an.y && an.x > an.z) ? min(tj.y, tj.z) : (an.y > an.z ? min(tj.x, tj.z) : min(tj.x, tj.y));
	float fade = 1.0 - smoothstep(0.2, 0.9, foot / u_period * 3.0);
	// A joint thinner than a pixel is drawn a pixel wide and fainter, so it stays a line.
	float joint = max(u_width, foot * 0.75);

	vec3 col = u_base;
	col *= 1.0 + u_tile_var * (h31(floor(tq) + 0.5) - 0.5) * 2.4 * fade;
	col *= 1.0 - 0.7 * (u_width / joint) * (1.0 - smoothstep(0.0, joint / u_period, j)) * fade;
	ALBEDO = col;
	ROUGHNESS = steady_roughness(u_rough, NORMAL);
	METALLIC = u_metal;
}
