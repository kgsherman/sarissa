// Painted and bare metal: per-plate shade and tint, discolouration, mill-finish banding, fine grain.
shader_type spatial;

#include "common.gdshaderinc"

uniform vec3 u_base : source_color = vec3(0.5);
uniform float u_metal : hint_range(0.0, 1.0) = 0.0;
uniform float u_rough : hint_range(0.0, 1.0) = 0.5;
uniform float u_var = 0.05;             // shade difference between pieces
uniform vec3 u_tint : source_color = vec3(1.0);
uniform float u_tint_amt = 0.0;         // how far some pieces drift toward the tint
uniform vec3 u_blotch : source_color = vec3(0.5);
uniform float u_blotch_amt = 0.0;       // large patches of discolouration
uniform float u_blotch_stretch = 1.0;
uniform float u_mottle = 0.05;
uniform float u_smudge = 0.08;          // roughness variation
uniform float u_rvar = 0.05;            // roughness difference between pieces
uniform float u_grain = 0.05;           // fine surface grain (bump)
uniform float u_grain_stretch = 1.0;
uniform float u_bands = 0.0;            // directional mill-finish banding

void fragment() {
	float r1 = h11(v_rnd * 127.1 + 0.37);
	float r2 = h11(v_rnd * 269.5 + 1.91);
	vec3 p = v_pos;
	float foot = length(fwidth(p));     // metres of surface covered by this pixel
	vec3 geo_normal = NORMAL;

	vec3 col = u_base;
	col *= 1.0 + u_var * (r1 * 2.0 - 1.0) * 1.5;
	col = mix(col, u_tint * (1.0 + u_var * (r1 * 2.0 - 1.0)), u_tint_amt * r2 * r2 * 0.85);
	float bl = smoothstep(0.50, 0.76, fbm3(p * vec3(0.55 / u_blotch_stretch, 0.55, 0.55) + r1 * 13.0, foot * 0.55));
	col = mix(col, u_blotch, bl * u_blotch_amt * 0.55);
	col *= 1.0 + u_mottle * (fbm3(p * 2.7 + 5.0, foot * 2.7) - 0.5) * 2.6;
	// The banding runs along the ship, so only its width across the grain matters.
	float bd_keep = keep(length(fwidth(p.yz)) * 26.0 * 1.2);
	float bd = bd_keep > 0.0 ? (vnoise(vec3(r1 * 40.0, p.y * 26.0, p.z * 26.0)) - 0.5) * bd_keep : 0.0;
	col *= 1.0 + u_bands * bd * 2.2;
	ALBEDO = max(col, vec3(0.0));

	float rough = clamp(u_rough + u_smudge * (fbm3(p * 1.3 + 17.0, foot * 1.3) - 0.5) * 2.2 + u_rvar * (r2 - 0.5) * 2.0
			+ u_bands * bd * 1.2, 0.05, 1.0);
	// Small glossy parts (bolts, fittings) a pixel or less across would sparkle; widen their highlight with distance.
	ROUGHNESS = steady_roughness(max(rough, min(0.5, foot * 14.0)), geo_normal);
	METALLIC = u_metal;

	float gf = 1.0 - smoothstep(0.12, 0.55, foot * 80.0);
	if (gf > 0.0 && u_grain > 0.0) {
		vec3 gp = p * vec3(80.0 / u_grain_stretch, 80.0, 80.0);
		float g0 = vnoise(gp);
		float gx = vnoise(gp + dFdx(gp));
		float gy = vnoise(gp + dFdy(gp));
		NORMAL = bump(VERTEX, geo_normal, vec2(gx - g0, gy - g0) * u_grain * 0.0016 * gf, FRONT_FACING);
	}
}
