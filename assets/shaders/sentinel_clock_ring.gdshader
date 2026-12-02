shader_type spatial;
render_mode unshaded, blend_mix, cull_disabled, depth_draw_never;

uniform vec4 outer_color : source_color = vec4(0.30, 0.95, 1.0, 1.0);
uniform vec4 inlay_color : source_color = vec4(1.0, 0.77, 0.32, 1.0);
uniform bool clock_face = true;

float stroke(float radius, float center, float thickness) {
	return 1.0 - smoothstep(thickness, thickness + max(fwidth(radius), 0.012), abs(radius - center));
}

void fragment() {
	vec2 p = (UV - 0.5) * 2.0;
	float r = length(p);
	float a = atan(p.y, p.x);
	float outer = stroke(r, 0.91, 0.017);
	float inner = stroke(r, 0.61, 0.014);
	float inlay;
	if (clock_face) {
		float divisions = abs(fract(a * 24.0 / TAU + 0.5) - 0.5);
		float ticks = (1.0 - smoothstep(0.03, 0.10, divisions)) * smoothstep(0.68, 0.70, r) * (1.0 - smoothstep(0.83, 0.85, r));
		float chevron = abs(fract(a * 8.0 / TAU + 0.5) - 0.5);
		float inset = stroke(r, 0.77 - chevron * 0.39, 0.011) * (1.0 - smoothstep(0.19, 0.22, chevron));
		inlay = max(ticks, inset);
	} else {
		inlay = stroke(r, 0.76, 0.012) * smoothstep(-0.2, 0.4, cos(a * 4.0));
	}
	float veil = exp(-90.0 * abs(r - 0.90)) + 0.42 * exp(-48.0 * abs(r - 0.62));
	ALBEDO = mix(outer_color.rgb, inlay_color.rgb, inlay) * 1.45;
	ALPHA = clamp(outer + inner * 0.70 + inlay + 0.15 * veil, 0.0, 1.0);
}
