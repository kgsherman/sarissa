// A plain self-lit colour, brighter than white: the plasma seen up the nozzle.
shader_type spatial;
render_mode unshaded, shadows_disabled;

uniform vec3 u_color = vec3(5.0, 2.6, 4.2);

void fragment() {
	ALBEDO = u_color;
}
