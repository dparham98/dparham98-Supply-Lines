shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_disabled, unshaded;

uniform sampler2D depth_tex : hint_depth_texture, filter_linear_mipmap;
uniform float soft_fade_distance : hint_range(0.05, 2.0) = 0.55;

varying vec4 v_custom;

float hash21(vec2 p) {
	p = fract(p * vec2(127.1, 311.7));
	p += dot(p, p + 34.5);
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
	mat2 rot = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8));
	for (int i = 0; i < 4; i++) {
		v += a * vnoise(p);
		p = rot * p * 2.06 + vec2(13.7, 29.3);
		a *= 0.5;
	}
	return v;
}

vec3 blackbody(float heat) {
	vec3 char_col = vec3(0.06, 0.045, 0.045);
	vec3 red_col = vec3(1.05, 0.14, 0.015);
	vec3 orange_col = vec3(1.95, 0.54, 0.05);
	vec3 core_col = vec3(2.45, 1.75, 0.68);
	vec3 c = mix(char_col, red_col, smoothstep(0.10, 0.38, heat));
	c = mix(c, orange_col, smoothstep(0.36, 0.72, heat));
	c = mix(c, core_col, smoothstep(0.72, 0.98, heat));
	return c;
}

void vertex() {
	// INSTANCE_CUSTOM: x = age (fireball) or timeline_t (flame), y = seed, z = mode (0=fireball, 1=flame), w = alpha
	v_custom = INSTANCE_CUSTOM;
	float mode = v_custom.z;
	vec3 sx = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	mat4 mv = VIEW_MATRIX * MODEL_MATRIX;
	if (mode < 0.5) {
		float rot = v_custom.y * 6.28318 + v_custom.x * 1.6;
		float c = cos(rot);
		float s = sin(rot);
		mv[0].xyz = vec3(c, s, 0.0) * sx.x;
		mv[1].xyz = vec3(-s, c, 0.0) * sx.y;
		mv[2].xyz = vec3(0.0, 0.0, 1.0) * sx.z;
	} else {
		mv[0].xyz = vec3(1.0, 0.0, 0.0) * sx.x;
		mv[1].xyz = vec3(0.0, 1.0, 0.0) * sx.y;
		mv[2].xyz = vec3(0.0, 0.0, 1.0) * sx.z;
	}
	MODELVIEW_MATRIX = mv;
}

void fragment() {
	float t_val = v_custom.x;
	float seed = v_custom.y;
	float mode = v_custom.z;
	float opacity = clamp(v_custom.w, 0.0, 1.0);

	float alpha = 0.0;
	float heat = 0.0;

	if (mode < 0.5) {
		// Boiling blackbody detonation cloud with turbulent billowing lobes & soot skin.
		float age = clamp(t_val, 0.0, 1.0);
		vec2 uv = UV * 2.0 - 1.0;
		float r = length(uv);
		if (r > 1.0) discard;

		vec2 p = uv * 2.5 + vec2(seed * 19.3, fract(seed * 5.7) * 23.9) - vec2(0.0, age * 1.5);
		vec2 warp = vec2(fbm(p + vec2(1.4, 2.3)), fbm(p - vec2(2.6, 0.9))) - 0.5;
		float n = fbm(p + warp * 1.45);
		float fine = fbm(p * 2.5 - warp);

		float ragged_r = r + (0.5 - n) * 0.55 + (0.5 - fine) * 0.22;
		float erode = mix(0.92, 0.45, age * age);
		alpha = smoothstep(erode, erode - 0.36, ragged_r) * smoothstep(1.0, 0.72, r) * opacity;

		// Incandescent center cracking through darker boiling char veins as the fireball ages.
		float cool = 1.0 - smoothstep(0.14, 0.88, age);
		float cracks = smoothstep(0.28, 0.78, n * 0.7 + fine * 0.3);
		heat = clamp((1.0 - r * 0.75) * (0.25 + 0.95 * cool) * mix(0.45, 1.35, cracks) - 0.18 * age, 0.0, 1.0);
	} else {
		// Ragged, flickering asymmetric flame plume (UV.y = 0 top, 1 bottom).
		float y_up = 1.0 - UV.y;
		float x_off = (UV.x - 0.5) * 2.0;

		vec2 fp = vec2(x_off * 1.9 + seed * 13.7, y_up * 2.8 - t_val * 3.2);
		float n1 = fbm(fp);
		float n2 = fbm(fp * 2.3 + vec2(n1 * 1.1, -t_val * 2.1));
		// Strong asymmetric turbulent flicker & forked flame tips.
		float curl = (n1 - 0.5) * 0.95 * pow(y_up, 0.7) + sin(t_val * 6.5 + seed * 15.0 + y_up * 5.0) * 0.16 * y_up;
		float w = mix(0.74, 0.24, pow(y_up, 0.75)) + (n2 - 0.5) * 0.35;
		float horiz = 1.0 - smoothstep(w * 0.18, w, abs(x_off - curl));
		float vert = smoothstep(0.0, 0.14, y_up) * smoothstep(1.0, 0.12, y_up);

		float density = horiz * vert * mix(0.32, 1.75, n1 * 0.55 + n2 * 0.45);
		alpha = smoothstep(0.30, 0.62, density) * opacity;
		// Deep fiery orange-red body with hot golden core only near the base.
		heat = clamp(density * 0.72 + (1.0 - y_up) * 0.28 - 0.14, 0.0, 0.92);
	}

	float scene_depth_raw = texture(depth_tex, SCREEN_UV).r;
	vec4 scene_ndc = vec4(SCREEN_UV * 2.0 - 1.0, scene_depth_raw, 1.0);
	vec4 scene_view = INV_PROJECTION_MATRIX * scene_ndc;
	float scene_z = -scene_view.z / max(scene_view.w, 0.0001);
	float frag_z = -VERTEX.z;
	float depth_fade = clamp((scene_z - frag_z) / soft_fade_distance, 0.0, 1.0);
	alpha *= smoothstep(0.0, 1.0, depth_fade);

	if (alpha < 0.01) discard;

	ALBEDO = blackbody(heat);
	ALPHA = clamp(alpha * 0.88, 0.0, 0.94);
}
