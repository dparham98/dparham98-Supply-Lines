shader_type spatial;
// Fog of war (docs/FOG_OF_WAR.md): one pass over the whole screen that darkens what lies outside the player's sight.
// It reads the scene's depth to find the ground under each pixel and looks it up in `shade`, whose alpha is 1 in
// fog and 0 in sight. With no shade set (the editor) it draws nothing.
render_mode unshaded, blend_mix, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
uniform sampler2D shade : hint_default_transparent, filter_linear, repeat_disable;
// The map's ground in world space: x and z of its first corner, then its size.
uniform vec4 map_rect = vec4(-250.0, -250.0, 500.0, 500.0);
// Fogged ground is mixed towards this colour: a dark, cool haze, not black, so the ground still reads under it. A
// Terrain3D ground also takes most of its own colour out under the fog (assets/shaders/terrain3d_ground.gdshader).
uniform vec3 fog_color : source_color = vec3(0.07, 0.085, 0.115);
uniform float strength : hint_range(0.0, 1.0) = 0.5;
// Metres over which the edge of sight fades. The shade's cells are 2 m across; this rounds their steps off.
uniform float edge_metres = 3.0;
void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}
void fragment() {
	float depth = textureLod(depth_texture, SCREEN_UV, 0.0).r;
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	view.xyz /= view.w;
	vec3 world = (INV_VIEW_MATRIX * vec4(view.xyz, 1.0)).xyz;
	vec2 uv = (world.xz - map_rect.xy) / map_rect.zw;
	uv = clamp(uv, vec2(0.0), vec2(1.0));
	vec2 reach = vec2(edge_metres) / map_rect.zw;
	float fog = texture(shade, uv).a * 0.28;
	fog += (texture(shade, uv + reach * vec2(1.0, 0.0)).a + texture(shade, uv - reach * vec2(1.0, 0.0)).a + texture(shade, uv + reach * vec2(0.0, 1.0)).a + texture(shade, uv - reach * vec2(0.0, 1.0)).a) * 0.11;
	fog += (texture(shade, uv + reach * vec2(0.7, 0.7)).a + texture(shade, uv - reach * vec2(0.7, 0.7)).a + texture(shade, uv + reach * vec2(0.7, -0.7)).a + texture(shade, uv - reach * vec2(0.7, -0.7)).a) * 0.07;
	fog = smoothstep(0.0, 1.0, fog);
	ALBEDO = fog_color;
	ALPHA = fog * strength;
}
