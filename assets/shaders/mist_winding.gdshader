shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_disabled, shadows_disabled;

// Each subdivided strip describes an open curl around the bank. Its two ends taper independently.
instance uniform float start_angle = 0.0;
instance uniform float sweep_angle = 2.7;
instance uniform float curl_radius = .76;
instance uniform float lift = 1.0;
instance uniform float fade = 1.0;

void vertex() {
	float u = UV.x;
	float side = UV.y * 2.0 - 1.0;
	float t = TIME * .3 + start_angle;
	float angle = start_angle + u * sweep_angle + .035 * sin(t);
	float width = pow(max(0.0, sin(PI * u)), .62);
	float wave = sin(u * 7.0 + t);
	float radius = curl_radius + .065 * wave + .09 * sin(u * 3.0 - t * .3);
	radius += width * side * (.027 + .019 * wave);
	float y = .30 + lift * (.48 + .31 * sin(u * 8.3 + t * .64)) + side * width * .20;
	// A raised curl at the tip gives the vapour a silhouette from a low three-quarter view.
	y += .42 * smoothstep(.68, .96, u) + .12 * sin(14.0 * u + t);
	VERTEX = vec3(cos(angle) * radius, y, sin(angle) * radius);
}

void fragment() {
	float side = abs(UV.y * 2.0 - 1.0);
	float edge = 1.0 - smoothstep(.10, 1.0, side);
	float taper = smoothstep(0., .13, UV.x) * (1.0 - smoothstep(.76, 1., UV.x));
	float fibre = .5 + .5 * sin(UV.x * 16.0 + UV.y * 5.0 - TIME * .5);
	ALBEDO = mix(vec3(.79,.88,.91), vec3(1.3,1.25,1.11), .32 + .45 * fibre);
	ALPHA = .32 * edge * taper * fade;
}
