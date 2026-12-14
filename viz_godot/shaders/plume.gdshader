// Engine exhaust: the glow of an expanding jet that is densest on its axis, drawn on a cone.
shader_type spatial;
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled;

varying vec3 v_n;
varying vec3 v_v;
varying float v_x;
varying float v_r;

void vertex() {
	v_r = max(length(VERTEX.yz), 1e-3);
	vec3 n = normalize(vec3(0.27, VERTEX.y / v_r, VERTEX.z / v_r));        // cone normal, analytic
	v_n = (MODELVIEW_MATRIX * vec4(n, 0.0)).xyz;
	v_v = -(MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
	v_x = VERTEX.x;
}

void fragment() {
	// For a ray crossing the cone, 1 - f*f is the squared miss distance from the axis as a fraction of
	// the radius, so a Gaussian in it gives a soft edge; the column thins as the jet widens. Front and
	// back faces each add half.
	float f = abs(dot(normalize(v_n), normalize(v_v)));
	float core = exp(-4.0 * (1.0 - f * f));
	float thin = pow(0.7 / v_r, 1.1);
	float fade = smoothstep(-42.0, -15.0, v_x);
	float a = core * thin * fade;
	ALBEDO = mix(vec3(0.30, 0.16, 0.95), vec3(1.0, 0.62, 0.95), clamp(a * 1.5, 0.0, 1.0)) * a * 1.5;
}
