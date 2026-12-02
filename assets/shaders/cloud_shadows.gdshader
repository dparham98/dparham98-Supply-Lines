shader_type spatial;
// Cloud shadows (docs/TWO_LAKES_MAP.md): one pass over the whole screen that dims the ground, and everything standing
// on it, under slow drifting clouds. Like the fog of war's pass it reads the scene's depth to find the point under
// each pixel. It only multiplies what is drawn, so it is drawing only: nothing in the game reads it.
render_mode unshaded, blend_mul, depth_draw_never, depth_test_disabled, cull_disabled, shadows_disabled, fog_disabled;
uniform sampler2D depth_texture : hint_depth_texture, filter_nearest;
// Metres across of the broad shapes of the clouds, and how far they travel each second.
uniform float cloud_metres = 120.0;
uniform vec2 drift = vec2(2.4, 1.0);
// Share of the ground in shadow, roughly, and how dark and what colour the shadow is.
uniform float cover : hint_range(0.0, 1.0) = 0.4;
uniform float strength : hint_range(0.0, 1.0) = 0.3;
uniform vec3 shade_color : source_color = vec3(0.6, 0.67, 0.8);
// Metres a shadow shifts for each metre of height, so it climbs a mountain as the sun's own shadows do.
uniform vec2 lean = vec2(-0.7, 0.3);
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
	return mix(mix(hash(cell), hash(cell + ivec2(1, 0)), f.x), mix(hash(cell + ivec2(0, 1)), hash(cell + ivec2(1, 1)), f.x), f.y);
}
float layered_noise(vec2 p) {
	float total = 0.0;
	float weight = 0.5;
	float sum = 0.0;
	for (int i = 0; i < 4; i++) {
		total += value_noise(p) * weight;
		sum += weight;
		weight *= 0.5;
		p = mat2(vec2(1.6, 1.2), vec2(-1.2, 1.6)) * p + vec2(17.3, 9.1);
	}
	return total / sum;
}
void vertex() {
	POSITION = vec4(VERTEX.xy, 1.0, 1.0);
}
void fragment() {
	float depth = textureLod(depth_texture, SCREEN_UV, 0.0).r;
	vec4 view = INV_PROJECTION_MATRIX * vec4(SCREEN_UV * 2.0 - 1.0, depth, 1.0);
	view.xyz /= view.w;
	vec3 world = (INV_VIEW_MATRIX * vec4(view.xyz, 1.0)).xyz;
	vec2 at = (world.xz + lean * world.y - drift * TIME) / cloud_metres;
	// Layered noise keeps close to one half, so the edge of a cloud is set a little either side of it.
	float edge = 0.5 + (0.5 - cover) * 0.34;
	float cloud = smoothstep(edge - 0.07, edge + 0.07, layered_noise(at));
	ALBEDO = mix(vec3(1.0), shade_color, cloud * strength);
}
