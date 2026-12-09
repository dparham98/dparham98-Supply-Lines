shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back, diffuse_burley, specular_schlick_ggx;

// Concept A — Sovereign Marquetry (King's Road circular junction medallion).
// 16-ray wooden Art Deco sunburst roundel in ivory-ash, warm honey-oak, and
// charred-ebony dagger inlays, framed by a charred-ebony curb ring with 8
// brushed-brass pins and centered on a domed luminous team-color resin cabochon.
// Computed in world-compass XZ offset from joint center so overlapping joints
// at bends and T-junctions align seamlessly regardless of segment yaw.

instance uniform vec4 team_color : source_color = vec4(0.16, 0.45, 0.95, 1.0);

uniform vec3 ivory_ash_color : source_color = vec3(0.86, 0.78, 0.63);
uniform vec3 honey_oak_color : source_color = vec3(0.73, 0.49, 0.25);
uniform vec3 seam_color : source_color = vec3(0.20, 0.13, 0.07);
uniform vec3 charred_ebony_color : source_color = vec3(0.10, 0.09, 0.09);
uniform vec3 brass_color : source_color = vec3(0.83, 0.66, 0.31);
uniform float glow_energy : hint_range(0.2, 4.0) = 1.30;

varying vec2 joint_xz;
varying vec2 world_xz;
varying float top_face;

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
	float warp = value_noise(vec2(p.x * 0.7, p.y * 2.4)) * 2.1;
	float rings = sin(p.y * 20.0 + warp * 4.5) * 0.5 + 0.5;
	float fine = value_noise(vec2(p.x * 2.2, p.y * 34.0));
	return mix(rings, fine, 0.45);
}

// Half-width fraction (0..1 of sector half-span) of the tapered ebony dagger ray.
float ebony_ray_width(float rn) {
	float swell = smoothstep(0.0, 0.22, rn);
	float taper = 1.0 - smoothstep(0.22, 0.96, rn);
	return mix(0.16, 0.34, swell) * taper;
}

float joint_height(vec2 p) {
	float r = length(p);
	float theta = atan(p.y, p.x);
	float a = mod(theta + 6.2831853, 6.2831853);

	// Outer ground chamfer (1.44 .. 1.50 m)
	if (r >= 1.44) {
		float t = clamp((1.50 - r) / 0.06, 0.0, 1.0);
		return 0.030 * smoothstep(0.0, 1.0, t);
	}

	// Charred ebony outer curb ring (1.24 .. 1.44 m) + 8 brass pins
	if (r >= 1.24) {
		float u = (r - 1.24) / 0.20;
		float crown = pow(sin(clamp(u, 0.0, 1.0) * 3.14159265), 0.55);
		float h = 0.024 + 0.022 * crown;
		float pin_span = 6.2831853 / 8.0;
		float pin_angle = (floor(a / pin_span) + 0.5) * pin_span;
		vec2 pin_pos = vec2(cos(pin_angle), sin(pin_angle)) * 1.34;
		float pin_d = length(p - pin_pos);
		h += 0.008 * (1.0 - smoothstep(0.014, 0.028, pin_d));
		return h;
	}

	// Outer golden-oak / brushed-brass framing ring (1.13 .. 1.24 m)
	if (r >= 1.13) {
		float u = (r - 1.13) / (1.24 - 1.13);
		float crown = sin(clamp(u, 0.0, 1.0) * 3.14159265);
		return 0.017 + 0.008 * crown;
	}

	// 16-ray Art Deco sunburst wood marquetry (0.41 .. 1.13 m)
	if (r >= 0.41) {
		float sector_span = 6.2831853 / 16.0;
		float s_u = fract(a / sector_span);
		float s_c = abs(s_u - 0.5) * 2.0;
		float rn = clamp((r - 0.41) / (1.13 - 0.41), 0.0, 1.0);
		float w = ebony_ray_width(rn);
		float needle_sdf = (s_c - w) * 0.5 * sector_span * r;
		float sector_edge = (1.0 - s_c) * 0.5 * sector_span * r;
		float seam = max(
			1.0 - smoothstep(0.003, 0.014, abs(needle_sdf)),
			1.0 - smoothstep(0.003, 0.014, sector_edge)
		);
		float ray_raise = (1.0 - smoothstep(-0.006, 0.006, needle_sdf)) * 0.0025;
		return 0.016 + ray_raise - 0.006 * seam;
	}

	// Inner brushed-gold signet bezel ring (0.30 .. 0.41 m)
	if (r >= 0.30) {
		float u = (r - 0.30) / (0.41 - 0.30);
		float crown = sin(clamp(u, 0.0, 1.0) * 3.14159265);
		return 0.019 + 0.010 * crown;
	}

	// Central domed luminous team-color resin cabochon (0.00 .. 0.30 m)
	float rn = clamp(r / 0.30, 0.0, 1.0);
	float dome = sqrt(max(0.0, 1.0 - rn * rn));
	// Thin gold filigree inner ring at r = 0.215
	float ring_bump = (1.0 - smoothstep(0.008, 0.020, abs(r - 0.215))) * 0.005;
	return 0.014 + 0.022 * dome + ring_bump;
}

void vertex() {
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	joint_xz = world_pos.xz - MODEL_MATRIX[3].xz;
	world_xz = world_pos.xz;
	top_face = NORMAL.y;
}

void fragment() {
	// Thin 1 cm vertical cylinder skirt: solid dark charred timber rim
	if (top_face < 0.5) {
		ALBEDO = charred_ebony_color * 0.65;
		ROUGHNESS = 0.65;
		METALLIC = 0.02;
	} else {
		vec2 p = joint_xz;
		float r = length(p);
		float theta = atan(p.y, p.x);
		float a = mod(theta + 6.2831853, 6.2831853);
		float fw = max(fwidth(p.x), fwidth(p.y)) * 1.1;

		float patina = value_noise(world_xz * 0.22) * 0.07 - 0.035;

		vec3 tc = team_color.rgb;
		float tc_peak = max(max(tc.r, max(tc.g, tc.b)), 0.22);
		vec3 glow_col = tc / tc_peak;

		vec3 albedo = ivory_ash_color;
		float rough = 0.60;
		float metal = 0.0;
		vec3 emissive = vec3(0.0);

		if (r >= 1.24) {
			// Charred ebony outer curb ring + 8 brushed-brass joinery pins
			float grain = wood_grain(vec2(a * 1.6, r * 16.0));
			albedo = charred_ebony_color * (0.78 + 0.44 * grain);
			rough = mix(0.56, 0.36, grain);
			metal = 0.04;

			float outer_ao = smoothstep(1.50, 1.42, r);
			albedo *= mix(0.32, 1.0, outer_ao);

			float pin_span = 6.2831853 / 8.0;
			float pin_angle = (floor(a / pin_span) + 0.5) * pin_span;
			vec2 pin_pos = vec2(cos(pin_angle), sin(pin_angle)) * 1.34;
			float pin_d = length(p - pin_pos);
			float pin_mask = 1.0 - smoothstep(0.019, 0.026 + fw * 0.5, pin_d);
			albedo = mix(albedo, brass_color, pin_mask);
			rough = mix(rough, 0.28, pin_mask);
			metal = mix(metal, 0.78, pin_mask);
		} else if (r >= 1.13) {
			// Outer golden-oak / brushed-brass Art Deco framing ring
			float grain = wood_grain(vec2(a * 2.2, r * 14.0));
			albedo = mix(honey_oak_color * 1.05, brass_color, 0.40) * (0.90 + 0.18 * grain);
			rough = 0.40;
			metal = 0.32;
			float seam_out = 1.0 - smoothstep(0.004, 0.014 + fw, 1.24 - r);
			float seam_in = 1.0 - smoothstep(0.004, 0.014 + fw, r - 1.13);
			// Subtle 16-segment radial joinery ticks around the framing ring
			float ring_span = 6.2831853 / 16.0;
			float ring_u = fract(a / ring_span);
			float ring_tick = 1.0 - smoothstep(0.003, 0.012 + fw, min(ring_u, 1.0 - ring_u) * ring_span * r);
			float seam = max(max(seam_out, seam_in), ring_tick * 0.75);
			albedo = mix(albedo, seam_color, seam);
			rough = mix(rough, 0.82, seam);
			metal = mix(metal, 0.0, seam);
		} else if (r >= 0.41) {
			// 16-ray Art Deco sunburst wood marquetry
			float sector_span = 6.2831853 / 16.0;
			float s_idx = floor(a / sector_span);
			float s_u = fract(a / sector_span);
			float s_c = abs(s_u - 0.5) * 2.0;

			float rn = clamp((r - 0.41) / (1.13 - 0.41), 0.0, 1.0);
			float w = ebony_ray_width(rn);
			float needle_sdf = (s_c - w) * 0.5 * sector_span * r;
			float sector_edge = (1.0 - s_c) * 0.5 * sector_span * r;

			float tone_hash = hash21(vec2(s_idx + 11.0, floor(s_u * 2.0) + 5.0));
			float grain = wood_grain(vec2(r * 2.4 + tone_hash * 3.1, s_u * 2.8));

			// Flanking pale ivory-ash & warm honey-oak wood wedges
			float is_oak = step(0.5, s_u);
			vec3 ash = ivory_ash_color * (0.92 + 0.12 * tone_hash) * (0.87 + 0.22 * grain);
			vec3 oak = honey_oak_color * (0.89 + 0.18 * tone_hash) * (0.82 + 0.30 * grain);
			vec3 wood_col = mix(ash, oak, is_oak);
			float wood_rough = mix(0.62, 0.54, is_oak);

			// Tapered dark charred-ebony Art Deco dagger ray
			vec3 ebony_col = charred_ebony_color * (0.85 + 0.35 * grain);
			float ray_mask = 1.0 - smoothstep(-0.003 - fw * 0.5, 0.005 + fw * 0.5, needle_sdf);
			albedo = mix(wood_col, ebony_col, ray_mask);
			rough = mix(wood_rough, 0.42, ray_mask);
			metal = mix(0.0, 0.05, ray_mask);

			// Crisp dark miter joinery grooves along every ray and sector edge
			float seam_ray = 1.0 - smoothstep(0.003, 0.011 + fw, abs(needle_sdf));
			float seam_sec = 1.0 - smoothstep(0.003, 0.012 + fw, sector_edge);
			float seam = max(seam_ray, seam_sec);
			albedo = mix(albedo, seam_color, seam * 0.85);
			rough = mix(rough, 0.86, seam);
		} else if (r >= 0.30) {
			// Inner brushed-gold signet bezel ring
			float grain = wood_grain(vec2(a * 3.0, r * 22.0));
			albedo = brass_color * (0.92 + 0.14 * grain);
			rough = 0.28;
			metal = 0.78;
			float seam_out = 1.0 - smoothstep(0.003, 0.012 + fw, 0.41 - r);
			float seam_in = 1.0 - smoothstep(0.003, 0.012 + fw, r - 0.30);
			float seam = max(seam_out, seam_in);
			albedo = mix(albedo, seam_color * 0.7, seam);
			rough = mix(rough, 0.78, seam);
			metal = mix(metal, 0.0, seam);
		} else {
			// Central domed luminous team-color resin cabochon with deep jewel saturation
			float rn = clamp(r / 0.30, 0.0, 1.0);
			float core = exp(-rn * rn * 2.4);
			float center_glow = exp(-rn * rn * 7.5);
			vec3 deep_gem = glow_col * glow_col;
			vec3 core_tint = mix(glow_col, vec3(1.0, 0.96, 0.90), 0.22);

			albedo = mix(deep_gem * 0.20, glow_col * 0.58, core);
			rough = 0.12;
			metal = 0.06;
			emissive = (glow_col * (0.34 + 0.76 * core) + core_tint * center_glow * 0.42) * glow_energy;

			// Thin brushed-gold Art Deco concentric filigree ring inside the cabochon
			float ring_mask = 1.0 - smoothstep(0.012, 0.020 + fw * 0.5, abs(r - 0.215));
			// 4 cardinal micro-spokes bridging outer bezel to inner gold ring
			float card_dist = min(abs(p.x), abs(p.y));
			float spoke_mask = (1.0 - smoothstep(0.010, 0.017 + fw * 0.5, card_dist)) * smoothstep(0.20, 0.22, r);
			float gold_filigree = max(ring_mask, spoke_mask);

			albedo = mix(albedo, brass_color, gold_filigree);
			rough = mix(rough, 0.26, gold_filigree);
			metal = mix(metal, 0.82, gold_filigree);
			emissive *= (1.0 - gold_filigree);
		}

		albedo = clamp(albedo * (1.0 + patina), vec3(0.02), vec3(1.0));

		// Analytical world-XZ bevel normal on the horizontal top cap
		float eps = 0.006;
		float hx = (joint_height(p + vec2(eps, 0.0)) - joint_height(p - vec2(eps, 0.0))) / (2.0 * eps);
		float hz = (joint_height(p + vec2(0.0, eps)) - joint_height(p - vec2(0.0, eps))) / (2.0 * eps);
		vec3 wn = normalize(vec3(-hx * 1.45, 1.0, -hz * 1.45));
		NORMAL = normalize((VIEW_MATRIX * vec4(wn, 0.0)).xyz);

		ALBEDO = albedo;
		ROUGHNESS = clamp(rough, 0.12, 0.96);
		METALLIC = metal;
		SPECULAR = 0.55;
		EMISSION = emissive;
	}
}
