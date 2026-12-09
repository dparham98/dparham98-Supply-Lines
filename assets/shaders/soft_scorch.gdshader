shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled;

uniform float progress : hint_range(0.0, 1.0) = 1.0;
uniform float fade_alpha : hint_range(0.0, 1.0) = 1.0;
uniform float oil_sheen : hint_range(0.0, 1.0) = 0.0;
uniform float seed = 1.7;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash21(i), hash21(i + vec2(1.0, 0.0)), f.x),
		mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), f.x),
		f.y
	);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p = p * 2.08 + vec2(7.3, 19.1);
		a *= 0.5;
	}
	return v;
}

void fragment() {
	vec2 uv = UV * 2.0 - 1.0;
	float r = length(uv);
	if (r > 1.0) discard;

	vec2 p = uv * 3.1 + vec2(seed * 9.3, seed * 4.1);
	float n = fbm(p);
	float detail = fbm(p * 2.3 + vec2(n * 1.4));
	float radius_limit = mix(0.2, 1.0, progress);
	float ragged_r = r / max(radius_limit, 0.001) + (n - 0.52) * 0.42 + (detail - 0.5) * 0.16;

	float soot = smoothstep(1.0, 0.18, ragged_r);
	float alpha = soot * fade_alpha * mix(0.86, 0.94, oil_sheen);
	if (alpha < 0.01) discard;

	vec3 char_core = vec3(0.018, 0.016, 0.015);
	vec3 warm_ash = vec3(0.09, 0.072, 0.055);
	vec3 col = mix(warm_ash, char_core, smoothstep(0.15, 0.72, soot));

	// Subtle iridescent oil sheen on ruptured Depot Truck fuel pools.
	float puddle = smoothstep(0.45, 0.82, soot) * oil_sheen;
	if (puddle > 0.01) {
		float sheen = sin(n * 14.0 + r * 8.0) * 0.5 + 0.5;
		vec3 oil_tint = mix(vec3(0.04, 0.06, 0.10), vec3(0.09, 0.04, 0.08), sheen);
		col = mix(col, oil_tint, puddle * 0.42);
	}

	ALBEDO = col;
	ROUGHNESS = mix(0.95, 0.12, puddle);
	METALLIC = puddle * 0.35;
	ALPHA = alpha;
}
