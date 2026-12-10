shader_type spatial;
render_mode blend_mix, cull_back, depth_draw_never, diffuse_burley;

// Soft billowing plunge-pool water spray mist plumes (spray_1..6) for Cyborg Hydro Dam.
uniform float spray_intensity : hint_range(0.0, 1.0) = 1.0;
uniform vec3 mist_color : source_color = vec3(0.88, 0.95, 0.98);

float hash(ivec2 p) {
	uint h = uint(p.x) * 1597334677u + uint(p.y) * 3812015801u;
	h = (h ^ (h >> 15u)) * 2246822519u;
	h = (h ^ (h >> 13u)) * 3266489917u;
	h = h ^ (h >> 16u);
	return float(h) / 4294967295.0;
}

float value_noise(vec2 p) {
	ivec2 cell = ivec2(floor(p));
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(
		mix(hash(cell), hash(cell + ivec2(1, 0)), f.x),
		mix(hash(cell + ivec2(0, 1)), hash(cell + ivec2(1, 1)), f.x),
		f.y
	);
}

void fragment() {
	float fres = pow(max(dot(NORMAL, VIEW), 0.0), 2.35);
	float n = value_noise(UV * 6.5 + vec2(TIME * 0.7, -TIME * 1.4)) * 0.65 + value_noise(UV * 13.0 - vec2(TIME * 1.1, TIME * 1.8)) * 0.35;
	ALBEDO = mist_color;
	ROUGHNESS = 0.88;
	EMISSION = mist_color * (0.16 * spray_intensity);
	ALPHA = clamp(fres * smoothstep(0.28, 0.85, n) * 0.62 * spray_intensity, 0.0, 0.56);
}
