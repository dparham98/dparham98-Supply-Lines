shader_type spatial;
// A model's plain-colour surfaces folded into one (scripts/tools/merge_model_parts.gd, flatten; docs/PERFORMANCE.md).
// The vertex colour is the surface's albedo in sRGB, UV2 its roughness (x) and metallic (y); the rest is a
// StandardMaterial3D's defaults, so it shades as the separate materials did.
render_mode blend_mix, depth_draw_opaque, cull_disabled, diffuse_burley, specular_schlick_ggx;

void fragment() {
	vec3 c = COLOR.rgb;
	ALBEDO = mix(pow((c + vec3(0.055)) * (1.0 / 1.055), vec3(2.4)), c * (1.0 / 12.92), lessThan(c, vec3(0.04045)));
	ROUGHNESS = UV2.x;
	METALLIC = UV2.y;
	SPECULAR = 0.5;
}
