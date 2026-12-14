// Dark optical glass. With a film thickness set, reflections take the colour of an anti-reflection
// coating, which shifts with the viewing angle.
shader_type spatial;

uniform vec3 u_base : source_color = vec3(0.004, 0.004, 0.006);
uniform float u_film = 0.0;             // coating thickness in nanometres; 0 for uncoated glass

void fragment() {
	ALBEDO = u_base;
	ROUGHNESS = 0.04;
	METALLIC = 0.0;
	CLEARCOAT = 1.0;
	CLEARCOAT_ROUGHNESS = 0.03;
	if (u_film > 0.0) {
		float mu = clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0);
		// optical path through the film, in wavelengths, for red, green and blue
		vec3 phase = 2.0 * 1.7 * u_film * sqrt(1.0 - (1.0 - mu * mu) / (1.7 * 1.7)) / vec3(640.0, 540.0, 450.0);
		vec3 film = 0.5 - 0.5 * cos(6.2831853 * phase);
		ALBEDO = mix(u_base, film, 0.75);
		METALLIC = 0.85;
		CLEARCOAT = 0.0;
	}
}
