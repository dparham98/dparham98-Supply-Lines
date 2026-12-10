shader_type spatial;
render_mode blend_mix, cull_back, depth_draw_opaque, diffuse_burley, specular_schlick_ggx;

// Tailrace plunge pool & upstream intake reservoir shader harmonizing with Two Lakes map_water.gdshader.
uniform float turbulence : hint_range(0.0, 1.0) = 1.0;
uniform float is_tailrace : hint_range(0.0, 1.0) = 1.0;
uniform vec3 water_shallow : source_color = vec3(0.20, 0.47, 0.46);
uniform vec3 water_deep : source_color = vec3(0.075, 0.235, 0.320);
uniform vec3 foam_color : source_color = vec3(0.86, 0.93, 0.95);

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
		p = mat2(vec2(1.6, 1.15), vec2(-1.15, 1.6)) * p + vec2(15.3, 8.7);
	}
	return total / sum;
}

void vertex() {
	float amp = mix(0.008, 0.022, is_tailrace * turbulence);
	float chop = sin(UV.x * 26.0 + TIME * 2.6) * cos(UV.y * 22.0 + TIME * 3.4);
	VERTEX.y += chop * amp;
}

void fragment() {
	float flow_spd = mix(0.14, mix(0.25, 1.35, turbulence), is_tailrace);
	// Outward flow along -UV.y (from UV.y=1 wall side toward UV.y=0 outer apron / sluice lip)
	vec2 p_a = UV * vec2(8.0, 4.5) + vec2(TIME * 0.14, TIME * flow_spd);
	vec2 p_b = UV * vec2(14.0, 9.0) + vec2(-TIME * 0.18, TIME * flow_spd * 1.45);
	float n_a = layered_noise(p_a, 3);
	float n_b = value_noise(p_b);
	float level = n_a * 0.65 + n_b * 0.35;

	float nx = (layered_noise(p_a + vec2(0.06, 0.0), 2) - n_a) / 0.06;
	float ny = (layered_noise(p_a + vec2(0.0, 0.06), 2) - n_a) / 0.06;
	vec2 ripple = vec2(-nx, -ny) * 0.24 * (0.45 + 0.55 * turbulence);

	// Base water tint
	float shallow_band = is_tailrace * (0.35 + 0.45 * smoothstep(0.45, 0.96, UV.y));
	vec3 base_col = mix(water_deep, water_shallow, clamp(shallow_band + (level - 0.5) * 0.30, 0.0, 1.0));

	float foam = 0.0;
	if (is_tailrace > 0.5) {
		// 3 concentrated plunge boils aligned with bays at U = (0.494, 0.690, 0.885), UV.y = 0.66
		float boil = 0.0;
		for (int i = 0; i < 3; i++) {
			float cx = 0.494 + float(i) * 0.1955;
			vec2 d = vec2((UV.x - cx) * 1.45, (UV.y - 0.66) * 1.10);
			float dist = length(d);
			float ring = smoothstep(0.32, 0.04, dist) * (0.45 + 0.55 * sin(dist * 34.0 - TIME * 5.5) * 0.5 + 0.5);
			boil = max(boil, ring);
		}
		// Turbulent wake radiating outward from the turbine bunker across the concrete basin
		float wall_foam = smoothstep(0.76, 0.98, UV.y) * smoothstep(0.28, 0.96, UV.x);
		float wake_foam = smoothstep(0.48, 0.72, level) * (0.35 + 0.65 * UV.y);
		foam = clamp((boil * 0.92 + wall_foam * 0.55 + wake_foam * 0.65) * mix(0.22, 1.0, turbulence), 0.0, 1.0);
	} else {
		// Upper reservoir: tranquil reflective water with gentle retaining-wall lap foam & intake draw ripples
		float rim = smoothstep(0.86, 0.99, UV.y) + (1.0 - smoothstep(0.01, 0.14, UV.y));
		float wall_x = (1.0 - smoothstep(0.01, 0.09, UV.x)) + smoothstep(0.91, 0.99, UV.x);
		foam = clamp(max(rim, wall_x) * smoothstep(0.42, 0.70, n_a) * 0.42, 0.0, 1.0);
	}

	// Crisp sunlight water glints
	float glint = smoothstep(0.76, 0.88, value_noise(UV * 26.0 + vec2(TIME * 0.8, TIME * 0.5)) * n_b) * (0.35 + 0.65 * turbulence);
	vec3 col = mix(base_col, foam_color, foam);

	ALBEDO = col;
	ROUGHNESS = mix(0.09, 0.72, foam);
	SPECULAR = 0.68;
	NORMAL_MAP = vec3(clamp(vec2(0.5) + ripple, vec2(0.05), vec2(0.95)), 1.0);
	EMISSION = vec3(1.0, 0.97, 0.90) * glint * 0.65 + foam_color * (foam * 0.06 * turbulence);
	ALPHA = mix(0.86, 0.98, foam);
}
