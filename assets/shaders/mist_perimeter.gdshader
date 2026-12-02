shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

instance uniform float fade = 1.0;

void fragment() {
	vec2 p = (UV * 2.0 - 1.0) * 1.025;
	float r = length(p);
	float aa = max(fwidth(r), .001);
	float silver = 1.0 - smoothstep(.002, .002 + aa, abs(r - 1.0));
	float gold = 1.0 - smoothstep(.0015, .0015 + aa, abs(r - .980));
	ALBEDO = mix(vec3(1.24, .89, .40), vec3(1.18, 1.26, 1.25), silver);
	ALPHA = max(gold * .48, silver * .84) * fade;
}
