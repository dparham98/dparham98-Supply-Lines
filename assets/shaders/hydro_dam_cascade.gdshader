shader_type spatial;
render_mode blend_mix, cull_disabled, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Three Gorges Cyborg Hydro Dam waterfall cascade shader.
// Blender v=0 (crest) exports as glTF UV.y=1.0; v=1 (plunge) exports as UV.y=0.0.
uniform float flow_intensity : hint_range(0.0, 1.0) = 1.0;
uniform vec3 deep_teal : source_color = vec3(0.055, 0.245, 0.340);
uniform vec3 rapid_cyan : source_color = vec3(0.185, 0.485, 0.515);
uniform vec3 foam_color : source_color = vec3(0.880, 0.945, 0.965);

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

float layered_noise(vec2 p, int layers) {
	float total = 0.0;
	float weight = 0.5;
	float sum = 0.0;
	for (int i = 0; i < layers; i++) {
		total += value_noise(p) * weight;
		sum += weight;
		weight *= 0.5;
		p = mat2(vec2(1.55, 0.95), vec2(-0.95, 1.55)) * p + vec2(11.7, 6.3);
	}
	return total / sum;
}

void vertex() {
	float speed = mix(0.6, 5.2, flow_intensity);
	float amp = mix(0.004, 0.026, flow_intensity) * sin(UV.x * PI);
	float surge = sin(UV.y * 22.0 + TIME * speed) * 0.65 + sin(UV.y * 44.0 + UV.x * 9.0 + TIME * speed * 1.5) * 0.35;
	VERTEX += NORMAL * (surge * amp);
}

void fragment() {
	float speed = mix(0.18, 2.35, flow_intensity);
	float speed2 = speed * 1.48;
	// Sample UV.y + TIME*speed scrolls visible rapids DOWNWARD from UV.y=1 (crest) to UV.y=0 (plunge)
	vec2 p_fast = vec2(UV.x * 7.5, UV.y * 2.4 + TIME * speed);
	vec2 p_fine = vec2(UV.x * 15.0 + 3.1, UV.y * 4.5 + TIME * speed2);
	float stream_a = layered_noise(p_fast, 3);
	float stream_b = layered_noise(p_fine, 2);
	float level = stream_a * 0.65 + stream_b * 0.35;

	// Normal perturbation for crisp directional wet glints
	float nx = (layered_noise(p_fast + vec2(0.08, 0.0), 2) - stream_a) / 0.08;
	float ny = (layered_noise(p_fast + vec2(0.0, 0.08), 2) - stream_a) / 0.08;
	vec2 bent = vec2(-nx, -ny) * 0.28 * (0.35 + 0.65 * flow_intensity);

	// Aerated foam zones: sluice crest release (top UV.y ~ 1.0), pier wall edges, ski-jump bucket & plunge boil (bottom UV.y ~ 0.0)
	float crest_foam = smoothstep(0.80, 0.98, UV.y);
	float plunge_foam = 1.0 - smoothstep(0.04, 0.32, UV.y);
	float side_foam = (1.0 - smoothstep(0.02, 0.16, UV.x)) + smoothstep(0.84, 0.98, UV.x);
	float streak_foam = smoothstep(0.46, 0.72, level) * (0.28 + 0.72 * flow_intensity);
	float edge_boil = max(max(crest_foam * 0.85, plunge_foam * 0.95), side_foam * 0.65);
	float foam = clamp(streak_foam * 0.88 + edge_boil * (0.35 + 0.65 * flow_intensity) * (0.55 + 0.45 * stream_b), 0.0, 1.0);

	vec3 water_col = mix(deep_teal, rapid_cyan, clamp(level * 1.15 + 0.25 * (1.0 - UV.y), 0.0, 1.0));
	vec3 color = mix(water_col, foam_color, foam);

	float fresnel = pow(1.0 - max(dot(NORMAL, VIEW), 0.0), 3.0);
	ALBEDO = color + vec3(0.10, 0.18, 0.22) * fresnel * (1.0 - foam);
	ROUGHNESS = mix(0.08, 0.68, foam);
	SPECULAR = 0.70;
	NORMAL_MAP = vec3(clamp(vec2(0.5) + bent, vec2(0.05), vec2(0.95)), 1.0);
	EMISSION = foam_color * (foam * 0.10 * flow_intensity);
	ALPHA = clamp(mix(0.80, 0.98, foam) * (0.72 + 0.28 * flow_intensity), 0.55, 0.98);
}
