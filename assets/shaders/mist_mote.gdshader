shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled;
instance uniform float fade = 1.0;
void fragment() {
	ALBEDO = vec3(2.8, 1.8, .56);
	ALPHA = fade * .82;
}
