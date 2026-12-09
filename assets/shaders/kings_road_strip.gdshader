shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// Concept A — Sovereign Marquetry (King's Road straight run).
// Precision-milled Arthurian Art Deco timber parquet (0.5 Wood / m):
// bleached ivory-ash & warm honey-oak 45-degree chevrons bounded by
// charred ebony (shou sugi ban) curb rails, brushed-brass joinery pins,
// and a recessed team-colored luminous guide conduit along the centerline.

instance uniform float span_length = 4.0;
instance uniform vec4 team_color : source_color = vec4(0.16, 0.45, 0.95, 1.0);

uniform vec3 ivory_ash_color : source_color = vec3(0.86, 0.78, 0.63);
uniform vec3 honey_oak_color : source_color = vec3(0.73, 0.49, 0.25);
uniform vec3 seam_color : source_color = vec3(0.20, 0.13, 0.07);
uniform vec3 charred_ebony_color : source_color = vec3(0.10, 0.09, 0.09);
uniform vec3 brass_color : source_color = vec3(0.83, 0.66, 0.31);
uniform float glow_energy : hint_range(0.2, 4.0) = 1.25;

varying vec2 road_pos;
varying vec2 world_xz;
varying vec3 world_right;
varying vec3 world_up;
varying vec3 world_fwd;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float value_noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float wood_grain(vec2 p) {
	float warp = value_noise(vec2(p.x * 0.6, p.y * 2.2)) * 2.4;
	float rings = sin(p.y * 22.0 + warp * 5.0) * 0.5 + 0.5;
	float fine = value_noise(vec2(p.x * 2.5, p.y * 38.0));
	return mix(rings, fine, 0.45);
}

// Evaluates surface relief height (metres) for analytical bevel normals.
float road_height(vec2 p) {
	float ax = abs(p.x);
	float z = p.y;

	// Outer ground contact bevel (1.44 .. 1.50 m)
	if (ax >= 1.44) {
		float t = clamp((1.50 - ax) / 0.06, 0.0, 1.0);
		return 0.030 * smoothstep(0.0, 1.0, t);
	}

	// Charred ebony curb rail (1.24 .. 1.44 m)
	if (ax >= 1.24) {
		float u = (ax - 1.24) / 0.20;
		float crown = pow(sin(clamp(u, 0.0, 1.0) * 3.14159265), 0.55);
		float h = 0.024 + 0.022 * crown;
		// Rail timber butt-joints every 1.80 m
		float seg_z = mod(z, 1.80);
		float joint_dist = min(seg_z, 1.80 - seg_z);
		h -= 0.009 * (1.0 - smoothstep(0.004, 0.020, joint_dist));
		// Brushed-brass joinery pins flanking each rail joint
		float pin_d1 = length(vec2(ax - 1.34, seg_z - 0.16));
		float pin_d2 = length(vec2(ax - 1.34, seg_z - 1.64));
		float pin_d = min(pin_d1, pin_d2);
		h += 0.008 * (1.0 - smoothstep(0.014, 0.026, pin_d));
		return h;
	}

	// Inner golden-wood / brass framing border (1.165 .. 1.24 m)
	if (ax >= 1.165) {
		float groove_out = 1.0 - smoothstep(0.003, 0.016, 1.24 - ax);
		float groove_in = 1.0 - smoothstep(0.003, 0.015, ax - 1.165);
		return 0.020 - 0.009 * max(groove_out, groove_in);
	}

	// Recessed centerline guide channel & bezel (0.00 .. 0.138 m)
	if (ax < 0.138) {
		if (ax >= 0.084) {
			float u = (ax - 0.084) / (0.138 - 0.084);
			float lip = sin(clamp(u, 0.0, 1.0) * 3.14159265);
			return 0.015 + 0.009 * lip;
		}
		float u_ch = clamp(ax / 0.084, 0.0, 1.0);
		return 0.004 + 0.0035 * cos(u_ch * 1.5707963);
	}

	// 45-degree Art Deco chevron parquet planks (0.138 .. 1.165 m)
	float band_w = 0.36;
	float plank_l = 0.82;
	float diag_u = (z - ax) * 0.70710678;
	float diag_v = (z + ax) * 0.70710678;
	float band_id = floor(diag_u / band_w);
	float band_f = fract(diag_u / band_w);
	float band_edge = min(band_f, 1.0 - band_f) * band_w;

	float stagger = mod(band_id, 2.0) * 0.5 * plank_l;
	float plank_f = fract((diag_v + stagger) / plank_l);
	float plank_edge = min(plank_f, 1.0 - plank_f) * plank_l;

	float seam = max(
		1.0 - smoothstep(0.005, 0.018, band_edge),
		1.0 - smoothstep(0.004, 0.015, plank_edge)
	);
	float micro_grain = (wood_grain(vec2(diag_v * 1.3, diag_u * 2.2)) - 0.5) * 0.0018;
	return 0.016 - 0.007 * seam + micro_grain;
}

void vertex() {
	road_pos = vec2(VERTEX.x, VERTEX.z * max(span_length, 0.01));
	world_xz = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	world_right = normalize(MODEL_MATRIX[0].xyz);
	world_up = normalize(MODEL_MATRIX[1].xyz);
	world_fwd = normalize(MODEL_MATRIX[2].xyz);
}

void fragment() {
	float ax = abs(road_pos.x);
	float z = road_pos.y;
	float fw = max(fwidth(ax), fwidth(z)) * 1.1;

	// Subtle macro weathering across the map so long roads feel grounded.
	float patina = value_noise(world_xz * 0.22) * 0.08 - 0.04;

	vec3 albedo = ivory_ash_color;
	float rough = 0.62;
	float metal = 0.0;
	vec3 emissive = vec3(0.0);

	// Normalize team glow color so Player Cobalt and Enemy Crimson both read vividly.
	vec3 tc = team_color.rgb;
	float tc_peak = max(max(tc.r, max(tc.g, tc.b)), 0.22);
	vec3 glow_col = tc / tc_peak;

	if (ax >= 1.24) {
		// Charred ebony (shou sugi ban) curb rails + brushed-brass joinery pins
		float grain = wood_grain(vec2(z * 1.1, ax * 16.0));
		albedo = charred_ebony_color * (0.78 + 0.44 * grain);
		rough = mix(0.56, 0.36, grain);
		metal = 0.04;

		// Outer ground contact AO shadow
		float outer_ao = smoothstep(1.50, 1.42, ax);
		albedo *= mix(0.32, 1.0, outer_ao);

		// Rail butt-joints every 1.80 m
		float seg_z = mod(z, 1.80);
		float joint_dist = min(seg_z, 1.80 - seg_z);
		float joint_mask = 1.0 - smoothstep(0.004, 0.014 + fw, joint_dist);
		albedo = mix(albedo, charred_ebony_color * 0.28, joint_mask);
		rough = mix(rough, 0.85, joint_mask);

		// Brushed-brass joinery pins
		float pin_d = min(
			length(vec2(ax - 1.34, seg_z - 0.16)),
			length(vec2(ax - 1.34, seg_z - 1.64))
		);
		float pin_mask = 1.0 - smoothstep(0.017, 0.023 + fw * 0.5, pin_d);
		albedo = mix(albedo, brass_color, pin_mask);
		rough = mix(rough, 0.28, pin_mask);
		metal = mix(metal, 0.78, pin_mask);
	} else if (ax >= 1.165) {
		// Inner golden-oak / brushed-brass Art Deco trim fillet
		float grain = wood_grain(vec2(z * 1.4, ax * 14.0));
		albedo = mix(honey_oak_color * 1.06, brass_color, 0.38) * (0.90 + 0.18 * grain);
		rough = 0.42;
		metal = 0.28;
		float seam_out = 1.0 - smoothstep(0.004, 0.014 + fw, 1.24 - ax);
		float seam_in = 1.0 - smoothstep(0.004, 0.013 + fw, ax - 1.165);
		float seam = max(seam_out, seam_in);
		albedo = mix(albedo, seam_color, seam);
		rough = mix(rough, 0.82, seam);
		metal = mix(metal, 0.0, seam);
	} else if (ax < 0.138) {
		// Centerline recessed luminous team-color conduit & brass-oak lip
		if (ax >= 0.084) {
			float grain = wood_grain(vec2(z * 1.6, ax * 18.0));
			albedo = mix(honey_oak_color, brass_color, 0.55) * (0.88 + 0.20 * grain);
			rough = 0.35;
			metal = 0.48;
			float outer_seam = 1.0 - smoothstep(0.004, 0.013 + fw, 0.138 - ax);
			float inner_seam = 1.0 - smoothstep(0.003, 0.012 + fw, ax - 0.084);
			float seam = max(outer_seam, inner_seam);
			albedo = mix(albedo, seam_color * 0.75, seam);
			rough = mix(rough, 0.80, seam);
			metal = mix(metal, 0.0, seam);
		} else {
			// Glowing team-colored resin conduit with rich jewel saturation and crisp filament
			float core = exp(-pow(ax / 0.052, 2.0));
			float filament = exp(-pow(ax / 0.017, 2.0));
			float facet = 0.92 + 0.08 * sin(z * 4.2);
			vec3 deep_gem = glow_col * glow_col;
			vec3 core_tint = mix(glow_col, vec3(1.0, 0.96, 0.90), 0.24);
			albedo = mix(deep_gem * 0.22, glow_col * 0.55, core);
			rough = 0.14;
			metal = 0.05;
			emissive = (glow_col * core * 0.95 + core_tint * filament * 0.55) * glow_energy * facet;
		}
	} else {
		// 45-degree Art Deco chevron parquet planks (ivory-ash & warm honey-oak)
		float band_w = 0.36;
		float plank_l = 0.82;
		float diag_u = (z - ax) * 0.70710678;
		float diag_v = (z + ax) * 0.70710678;
		float band_id = floor(diag_u / band_w);
		float band_f = fract(diag_u / band_w);
		float band_edge = min(band_f, 1.0 - band_f) * band_w;

		float stagger = mod(band_id, 2.0) * 0.5 * plank_l;
		float plank_id = floor((diag_v + stagger) / plank_l);
		float plank_f = fract((diag_v + stagger) / plank_l);
		float plank_edge = min(plank_f, 1.0 - plank_f) * plank_l;

		float is_oak = mod(abs(band_id), 2.0);
		float tone_hash = hash21(vec2(band_id + 17.0, plank_id + 31.0));
		float grain = wood_grain(vec2((diag_v + tone_hash * 3.7) * 1.4, (diag_u + tone_hash * 1.9) * 2.6));

		vec3 ash = ivory_ash_color * (0.92 + 0.12 * tone_hash) * (0.87 + 0.22 * grain);
		vec3 oak = honey_oak_color * (0.89 + 0.18 * tone_hash) * (0.82 + 0.30 * grain);
		albedo = mix(ash, oak, is_oak);
		rough = mix(0.64, 0.56, is_oak) + (0.5 - grain) * 0.08;

		// Crisp anti-aliased dark miter seams between parquet planks
		float seam_band = 1.0 - smoothstep(0.005, 0.015 + fw, band_edge);
		float seam_butt = 1.0 - smoothstep(0.004, 0.013 + fw, plank_edge);
		float seam = max(seam_band, seam_butt);
		albedo = mix(albedo, seam_color, seam * 0.88);
		rough = mix(rough, 0.88, seam);
	}

	// Subtle world-space surface patina (keeps wood warm and grounded)
	albedo = clamp(albedo * (1.0 + patina), vec3(0.02), vec3(1.0));

	// Analytical bevel normal from height field (immune to non-uniform Strip Z-scaling)
	float eps = 0.006;
	float hx = (road_height(road_pos + vec2(eps, 0.0)) - road_height(road_pos - vec2(eps, 0.0))) / (2.0 * eps);
	float hz = (road_height(road_pos + vec2(0.0, eps)) - road_height(road_pos - vec2(0.0, eps))) / (2.0 * eps);
	vec3 wn = normalize(world_up - world_right * (hx * 1.35) - world_fwd * (hz * 1.35));
	NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

	ALBEDO = albedo;
	ROUGHNESS = clamp(rough, 0.12, 0.96);
	METALLIC = metal;
	SPECULAR = 0.52;
	EMISSION = emissive;
}
