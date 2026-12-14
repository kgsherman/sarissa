// Low Earth orbit backdrop: a procedural Earth ray-traced per pixel (ocean, land, cloud decks,
// atmospheric limb), ported from the Cycles world shader the stills were rendered with.
//
// Godot also renders this shader into the sky's radiance map, which lights the ship: that is where
// the blue earthshine on the undersides comes from.
shader_type sky;

uniform vec3 u_nadir = vec3(0.0, -1.0, 0.0);   // unit vector toward the centre of the Earth
uniform vec3 u_sun = vec3(0.45, 0.70, 0.55);   // toward the sun (normalised in the shader)
uniform float u_e = 1.75;                      // sun irradiance / pi
uniform bool u_earth = true;                   // false = empty space
uniform float u_fill = 0.16;                   // soft light toward the sun, in the radiance map only

vec3 h33(vec3 p) {
	p = fract(p * vec3(0.1031, 0.1030, 0.0973));
	p += dot(p, p.yxz + 33.33);
	return fract((p.xxy + p.yxx) * p.zyx) * 2.0 - 1.0;
}

float gnoise(vec3 p) {
	vec3 i = floor(p);
	vec3 f = fract(p);
	vec3 u = f * f * f * (f * (f * 6.0 - 15.0) + 10.0);
	return mix(
		mix(mix(dot(h33(i), f), dot(h33(i + vec3(1.0, 0.0, 0.0)), f - vec3(1.0, 0.0, 0.0)), u.x),
			mix(dot(h33(i + vec3(0.0, 1.0, 0.0)), f - vec3(0.0, 1.0, 0.0)), dot(h33(i + vec3(1.0, 1.0, 0.0)), f - vec3(1.0, 1.0, 0.0)), u.x), u.y),
		mix(mix(dot(h33(i + vec3(0.0, 0.0, 1.0)), f - vec3(0.0, 0.0, 1.0)), dot(h33(i + vec3(1.0, 0.0, 1.0)), f - vec3(1.0, 0.0, 1.0)), u.x),
			mix(dot(h33(i + vec3(0.0, 1.0, 1.0)), f - vec3(0.0, 1.0, 1.0)), dot(h33(i + vec3(1.0, 1.0, 1.0)), f - vec3(1.0, 1.0, 1.0)), u.x), u.y),
		u.z);
}

// Fractal noise in 0..1, centred on 0.5.
float fbm(vec3 p, int oct, float rough) {
	float a = 1.0;
	float s = 0.0;
	float n = 0.0;
	for (int i = 0; i < 8; i++) {
		if (i >= oct) {
			break;
		}
		s += a * gnoise(p);
		n += a;
		p = p * 2.0 + 17.3;
		a *= rough;
	}
	return 0.5 + 0.85 * s / n;
}

void sky() {
	const float R = 6371.0;   // Earth radius, km
	const float H = 6791.0;   // orbit radius, km (420 km altitude)
	vec3 d = normalize(EYEDIR);
	vec3 sun = normalize(u_sun);
	vec3 c = u_nadir * H;
	float b = dot(d, c);
	float disc = b * b - (H * H - R * R);
	vec3 col = vec3(0.0);
	if (u_earth) {
		if (b > 0.0 && disc > 0.0) {
			float t = b - sqrt(disc);
			vec3 p = d * t - c;
			vec3 nn = p / R;
			float ndl = dot(nn, sun);
			float day = smoothstep(-0.06, 0.28, ndl);
			float irr = max(ndl, 0.0) * u_e;
			float mu = -dot(nn, d);
			vec3 q = vec3(nn.x * 0.36 + nn.y * 0.48 - nn.z * 0.80, -nn.x * 0.80 + nn.y * 0.60, nn.x * 0.48 + nn.y * 0.64 + nn.z * 0.60);
			// Continents come from unit-sphere coordinates; coastlines and ground texture from a local frame
			// measured in units of 100 km, which keeps float precision for kilometre-scale detail.
			vec3 ql = (p + u_nadir * R) * 0.01;
			float fine = fbm(ql * 1.3 + 9.0, 6, 0.62) - 0.5;
			float land = smoothstep(0.566, 0.576, fbm(q * 1.7, 7, 0.56) + fine * 0.11);
			float veg = fbm(q * 6.0 + 3.0, 4, 0.6) + fine * 0.5;
			vec3 land_col = mix(vec3(0.045, 0.07, 0.025), vec3(0.24, 0.18, 0.10), smoothstep(0.35, 0.65, veg));
			land_col *= 0.8 + 0.5 * fbm(ql * 5.0, 4, 0.6);
			vec3 ocean_col = mix(vec3(0.004, 0.015, 0.05), vec3(0.007, 0.028, 0.075), smoothstep(0.3, 0.7, fbm(q * 9.0, 2, 0.5)));
			vec3 surf = mix(ocean_col, land_col, land);
			// clouds: broad coverage from unit-sphere coordinates, structure from the local frame
			vec3 w = vec3(fbm(ql * 0.35, 2, 0.5), fbm(ql * 0.35 + 31.0, 2, 0.5), fbm(ql * 0.35 + 67.0, 2, 0.5));
			vec3 qw = ql + w * 1.6;
			float cov = fbm(qw * 0.28, 6, 0.6) * 0.62 + fbm(qw * 2.6, 5, 0.66) * 0.26 + (fbm(q * 2.2, 3, 0.5) - 0.5) * 0.5;
			float cloud = smoothstep(0.455, 0.60, cov);
			float thick = mix(0.50, 0.88, smoothstep(0.50, 0.78, cov));
			surf = mix(surf, vec3(thick), cloud);
			vec3 lit = surf * irr;
			// atmosphere: a blue veil that thickens toward the limb
			float haze = pow(1.0 - max(mu, 0.0), 3.0);
			float veil = 0.03 + haze * 0.5;
			lit = mix(lit, vec3(0.30, 0.52, 1.0) * day * u_e * 0.5, haze * 0.5);
			col = lit + vec3(0.20, 0.42, 1.0) * veil * day * u_e;
		} else if (b > 0.0) {
			// thin glowing limb just above the horizon
			float alt = sqrt(max(H * H - b * b, 0.0)) - R;
			float glow = min(exp(-alt / 14.0), 1.0);
			vec3 tn = normalize(d * b - c);
			float day_t = smoothstep(-0.06, 0.28, dot(tn, sun));
			col = vec3(0.16, 0.38, 1.0) * glow * day_t * u_e * 0.55;
		}
	}
	float sd = dot(d, sun);
	if (AT_CUBEMAP_PASS) {
		// Stands in for light bounced between sunlit parts of the ship, so polished metal does not go black.
		col += u_fill * vec3(1.0, 0.97, 0.92) * pow(max(sd * 0.5 + 0.5, 0.0), 3.0);
	} else {
		col += vec3(1.0, 0.96, 0.9) * 400.0 * smoothstep(0.99996, 0.99999, sd);   // the sun's disc
	}
	if (!AT_CUBEMAP_PASS) {
		// Measured in Godot 4.7's Compatibility renderer: what a sky shader writes to the visible
		// background is decoded as if it were sRGB, which crushed the Earth to a fraction of its
		// brightness. Encoding it here cancels that. The radiance map that lights the ship is not affected.
		col = mix(col * 12.92, 1.055 * pow(max(col, vec3(0.0)), vec3(1.0 / 2.4)) - 0.055, step(vec3(0.0031308), col));
	}
	COLOR = col;
}
