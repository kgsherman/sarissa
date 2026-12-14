// Carbon-carbon radiator panels and heat pipes. They glow when the radiators are deployed and
// carrying the reactor's waste heat: about 1,250 K at the root of each wing, cooler toward the tip.
shader_type spatial;

#include "common.gdshaderinc"

global uniform float radiator_glow;     // 0 when stowed and cold; set from scripts/main.gd

uniform vec3 u_base : source_color = vec3(0.03, 0.03, 0.032);
uniform float u_rough : hint_range(0.0, 1.0) = 0.72;
uniform float u_t_root = 1250.0;        // kelvin
uniform float u_t_tip = 1000.0;
uniform float u_strength = 0.06;
uniform bool u_fins = false;            // panel with heat pipes every 0.22 m (cooler between them)

void fragment() {
	float r1 = h11(v_rnd * 127.1 + 0.37);
	float r2 = h11(v_rnd * 269.5 + 1.91);
	vec3 p = v_pos;
	float foot = length(fwidth(p));

	float big = fbm3(p * 0.6 + r1 * 7.0, foot * 0.6);
	vec3 col = u_base * (0.85 + 0.3 * vnoise_f(p * 60.0, foot * 60.0));
	col = mix(col, vec3(0.07, 0.068, 0.065), smoothstep(0.5, 0.85, big));
	ALBEDO = col;
	ROUGHNESS = steady_roughness(u_rough, NORMAL);
	METALLIC = 0.0;

	float u = clamp((abs(v_ship.z) - 2.0) / 12.5, 0.0, 1.0);     // 0 at the wing root, 1 at the tip
	float temp = mix(u_t_root, u_t_tip, u);
	float k = pow(mix(1.0, 0.28, u), 2.0) * mix(0.82, 1.12, r2);
	if (u_fins) {
		// Bright at each heat pipe, dimmer between. From far away the stripes are narrower than a
		// pixel and would beat against the pixel grid, so they blend into their average brightness.
		float stripes = 1.0 - smoothstep(0.2, 0.5, fwidth(p.x) / 0.22);
		float fr = fract((p.x + 2.09) / 0.22);
		float dip = pow((0.5 - abs(fr - 0.5)) * 2.0, 1.3);       // 0 at a heat pipe, 1 midway between two
		temp *= mix(0.9391, mix(1.0, 0.86, dip), stripes);
		k *= mix(0.6159, pow(mix(1.0, 0.80, dip), 6.0), stripes);
	}
	vec3 bb = vec3(4.3, mix(0.04, 0.42, clamp((temp - 1000.0) / 400.0, 0.0, 1.0)), 0.0);   // black body, 1000 to 1400 K
	EMISSION = bb * k * u_strength * radiator_glow * mix(0.78, 1.12, smoothstep(0.2, 0.8, big));
}
