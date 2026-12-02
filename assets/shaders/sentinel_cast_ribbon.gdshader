shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;

// A subdivided strip follows a parabola. Its width faces the camera from either RTS or portrait view.
uniform vec4 pearl : source_color = vec4(0.86, 0.93, 1.0, 1.0);
uniform vec4 trim : source_color = vec4(1.0, 0.77, 0.32, 1.0);
uniform float half_width = 0.42;
uniform float turns = 2.2;
uniform bool prism = false;
instance uniform vec3 end_offset = vec3(0.5, 1.0, 0.0);
instance uniform vec3 bow = vec3(-0.36, 0.12, 0.0);
instance uniform float flight = 1.0;

void vertex() {
	float t = UV.x;
	vec3 path = end_offset * t + 4.0 * bow * t * (1.0 - t);
	vec3 tangent = end_offset + 4.0 * bow * (1.0 - 2.0 * t);
	vec3 eye = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz - path;
	vec3 normal = cross(tangent, eye);
	normal = length(normal) > 0.0001 ? normalize(normal) : vec3(1.0, 0.0, 0.0);
	float width = mix(0.27, 1.0, pow(max(0.0, sin(PI * t)), 0.65));
	VERTEX = path + normal * (UV.y * 2.0 - 1.0) * width * half_width;
}

void fragment() {
	float t = UV.x;
	float side = 2.0 * UV.y - 1.0;
	float head = smoothstep(t - 0.035, t + 0.015, flight);
	float retract = smoothstep(0.82, 1.65, flight);
	float tail = smoothstep(retract - 0.055, retract + 0.012, t);
	float phase = TAU * (t * turns - min(flight, 1.6) * 0.26);
	float density;
	vec3 color;
	if (prism) {
		float crystal = 1.0 - smoothstep(0.1, 0.50, abs(side));
		float gold = 1.0 - smoothstep(0.025, 0.12, abs(abs(side) - 0.64));
		density = crystal * 0.95 + gold * 0.74;
		color = mix(pearl.rgb, trim.rgb, gold);
	} else {
		float center = 0.23 * sin(phase);
		float mist = exp(-4.8 * (side - center) * (side - center));
		float fold = exp(-46.0 * pow(abs(side + 0.38 * sin(phase + 0.65)), 2.0));
		float silk = exp(-60.0 * pow(abs(side - 0.49 * cos(phase * 0.70)), 2.0));
		vec2 spark_uv = vec2(t * 23.0 - flight * 2.4, side * 2.85);
		vec2 cell = floor(spark_uv);
		float seed = fract(sin(dot(cell, vec2(37.19, 92.77))) * 9182.31);
		vec2 mote = abs(fract(spark_uv) - vec2(0.5, mix(0.19, 0.81, seed)));
		float gold = (1.0 - smoothstep(0.08, 0.22, mote.x + mote.y)) * step(0.56, seed);
		density = mist * 0.42 + fold * 0.34 + silk * 0.37 + gold;
		color = mix(pearl.rgb * (0.83 + 0.36 * silk), trim.rgb * 1.5, gold);
	}
	float edge = 1.0 - smoothstep(0.78, 1.0, abs(side));
	ALBEDO = color * 1.36;
	ALPHA = clamp(density * edge * head * tail, 0.0, 1.0);
}
