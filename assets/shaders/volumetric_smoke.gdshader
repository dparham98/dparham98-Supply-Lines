shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded;

uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
uniform float soft_fade_distance : hint_range(0.05, 3.0) = 0.95;
uniform vec3 smoke_lit_color : source_color = vec3(0.28, 0.27, 0.25);
uniform vec3 smoke_shadow_color : source_color = vec3(0.045, 0.048, 0.058);
uniform vec3 fire_glow_color : source_color = vec3(0.95, 0.26, 0.03);

varying vec4 v_custom;
varying float v_rot;

float hash21(vec2 p) {
	p = fract(p * vec2(123.34, 456.21));
	p += dot(p, p + 45.32);
	return fract(p.x * p.y);
}

float vnoise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	float a = hash21(i);
	float b = hash21(i + vec2(1.0, 0.0));
	float c = hash21(i + vec2(0.0, 1.0));
	float d = hash21(i + vec2(1.0, 1.0));
	return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
	float v = 0.0;
	float a = 0.5;
	mat2 rot = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p = rot * p * 2.04 + vec2(17.1, 31.7);
		a *= 0.5;
	}
	return v;
}

void vertex() {
	// INSTANCE_CUSTOM: x = normalized age (0..1), y = seed, z = fire under-glow (0..1), w = alpha weight
	v_custom = INSTANCE_CUSTOM;
	float age = v_custom.x;
	float seed = v_custom.y;
	v_rot = seed * 6.28318 + age * mix(-1.4, 1.4, fract(seed * 7.31));

	vec3 sx = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	float c = cos(v_rot);
	float s = sin(v_rot);
	mat4 mv = VIEW_MATRIX * MODEL_MATRIX;
	mv[0].xyz = vec3(c, s, 0.0) * sx.x;
	mv[1].xyz = vec3(-s, c, 0.0) * sx.y;
	mv[2].xyz = vec3(0.0, 0.0, 1.0) * sx.z;
	MODELVIEW_MATRIX = mv;
}

void fragment() {
	float age = clamp(v_custom.x, 0.0, 1.0);
	float seed = v_custom.y;
	float heat = clamp(v_custom.z, 0.0, 1.0);
	float opacity = clamp(v_custom.w, 0.0, 1.0);

	vec2 uv = UV * 2.0 - 1.0;
	if (dot(uv, uv) > 1.0) discard;

	// Multi-lobe turbulent cauliflower cloud silhouette so zero puffs read as simple circles.
	vec2 seed_off = vec2(seed * 23.7, fract(seed * 4.31) * 31.9);
	vec2 p = uv * 2.2 + seed_off + vec2(0.0, age * 0.75);
	vec2 warp = vec2(fbm(p + vec2(1.7, -1.1)), fbm(p + vec2(-2.3, 2.1))) - 0.5;
	float n = fbm(p + warp * 1.45);
	float detail = fbm(p * 2.4 - warp * 1.1);

	// 4 offset billowing sub-lobes carved by domain-warped FBM.
	vec2 w_uv = uv + warp * 0.42;
	float l0 = length(w_uv - vec2(0.0, 0.05)) * 1.12;
	float l1 = length(w_uv - vec2(-0.26, -0.18)) * 1.38;
	float l2 = length(w_uv - vec2(0.28, -0.12)) * 1.42;
	float l3 = length(w_uv - vec2(0.06, 0.26)) * 1.36;
	float cloud_r = min(min(l0, l1), min(l2, l3));

	float ragged_r = cloud_r + (0.52 - n) * 0.56 + (0.5 - detail) * 0.24;
	float erode_edge = mix(0.92, 0.48, age * age);
	float alpha = smoothstep(erode_edge, erode_edge - 0.44, ragged_r) * opacity;

	// Soft edge clamp near quad boundary so lobes never clip flat against the quad.
	alpha *= smoothstep(1.0, 0.72, length(uv));

	// Soft depth intersection fade against terrain and wreckage.
	float scene_depth_raw = texture(depth_tex, SCREEN_UV).r;
	vec4 scene_ndc = vec4(SCREEN_UV * 2.0 - 1.0, scene_depth_raw, 1.0);
	vec4 scene_view = INV_PROJECTION_MATRIX * scene_ndc;
	float scene_z = -scene_view.z / max(scene_view.w, 0.0001);
	float frag_z = -VERTEX.z;
	float depth_fade = clamp((scene_z - frag_z) / soft_fade_distance, 0.0, 1.0);
	alpha *= smoothstep(0.0, 1.0, depth_fade);

	if (alpha < 0.008) discard;

	// Painterly cumulus self-shadowing: cool slate-charcoal core, softer ash-grey sunlit billow ridges.
	float ridge = clamp(0.45 + dot(uv, vec2(-0.34, -0.46)) + (n - 0.48) * 0.75 + (detail - 0.5) * 0.35, 0.0, 1.0);
	vec3 lit_col = mix(smoke_lit_color * 0.58, smoke_lit_color * 1.08, age);
	vec3 shd_col = mix(smoke_shadow_color * 0.65, smoke_shadow_color * 1.55, age);
	vec3 col = mix(shd_col, lit_col, smoothstep(0.18, 0.90, ridge));

	// Subtle warm amber fire reflection ONLY on the lowest soot rim right above live flames.
	float bottom_rim = smoothstep(-0.15, 0.75, uv.y) * (1.0 - smoothstep(0.0, 0.35, age));
	float crevice = smoothstep(0.25, 0.80, 1.0 - n * 0.6);
	col += fire_glow_color * bottom_rim * crevice * heat * 0.34;

	ALBEDO = col;
	ALPHA = clamp(alpha * 0.72, 0.0, 0.84);
}
